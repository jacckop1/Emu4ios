#!/usr/bin/env python3
"""Validate authorized PS1 archives and package one disc set into the existing IPA."""
import argparse, hashlib, pathlib, plistlib, re, shutil, tempfile, zipfile, unicodedata
from pathlib import Path, PurePosixPath

ALLOWED={".cue",".bin",".chd",".iso",".img",".pbp",".m3u",".ccd",".sub",".exe"}
LIMIT=1024**3

def safe_name(name):
    p=PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name:
        raise ValueError("Unsafe member: "+name)
    return p

def stage_archive(src,dest):
    dest.mkdir()
    seen=set()
    total=0
    def accept(name,size):
        nonlocal total
        p=safe_name(name)
        if p.suffix.lower() not in ALLOWED or p.name.startswith(".") or "__MACOSX" in p.parts: return None
        if p.name.casefold() in seen: raise ValueError("Duplicate disc filename: "+p.name)
        seen.add(p.name.casefold())
        total+=size
        if total>LIMIT: raise ValueError("Unpacked disc files exceed 1 GiB")
        return p
    if zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            for item in z.infolist():
                if item.is_dir(): continue
                p=accept(item.filename,item.file_size)
                if p:
                    with z.open(item) as r,(dest/p.name).open("wb") as w: shutil.copyfileobj(r,w)
    else:
        import py7zr
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with py7zr.SevenZipFile(src,"r") as z:
                names=[]
                for item in z.list():
                    if item.is_directory: continue
                    p=accept(item.filename,item.uncompressed)
                    if p:
                        if getattr(item,"is_symlink",False): raise ValueError("Symlink")
                        names.append(item.filename)
                z.extract(path=root,targets=names)
            for name in names:
                p=root/name
                if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root.resolve()): raise ValueError("Invalid extracted file")
                shutil.move(p,dest/p.name)
    names={p.name.casefold():p.name for p in dest.iterdir()}
    cues=[p for p in dest.iterdir() if p.suffix.lower()==".cue"]
    for cue in cues:
        data=cue.read_text(encoding="utf-8-sig")
        def replace(m):
            name=m.group(2) or m.group(3)
            base=PurePosixPath(name.replace("\\","/")).name
            if base.casefold() not in names: raise ValueError("Missing CUE track: "+name)
            return m.group(1)+'"'+names[base.casefold()]+'"'+m.group(4)
        data,count=re.subn(r'(?im)^(\s*FILE\s+)(?:"([^"]+)"|(\S+))(\s+\S+[^\r\n]*)',replace,data)
        if not count: raise ValueError("CUE missing FILE")
        cue.write_text(data,encoding="utf-8")
    for p in dest.iterdir():
        if p.suffix.lower()==".m3u":
            lines=[]
            for line in p.read_text(encoding="utf-8-sig").splitlines():
                line=line.strip()
                if not line or line.startswith("#"): lines.append(line); continue
                name=PurePosixPath(line.replace("\\","/")).name
                if name.casefold() not in names: raise ValueError("Missing playlist disc: "+name)
                lines.append(names[name.casefold()])
            p.write_text("\n".join(lines)+"\n",encoding="utf-8")
    if not cues and not any(p.suffix.lower() in {".chd",".iso",".img",".pbp",".ccd",".exe",".m3u",".bin"} for p in dest.iterdir()):
        raise ValueError("No playable disc")
    h=hashlib.sha256()
    with src.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    (dest/"pack-id.txt").write_text(h.hexdigest())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("base",type=Path);p.add_argument("archive",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--name",required=True);p.add_argument("--slug",required=True)
    a=p.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}",a.slug): raise ValueError("Invalid bundle slug")
    with tempfile.TemporaryDirectory() as td:
        stage=Path(td)/"BundledPSX"
        stage_archive(a.archive,stage)
        with zipfile.ZipFile(a.base) as z:
            infos=[n for n in z.namelist() if n.startswith("Payload/") and n.count("/")==2 and n.endswith(".app/Info.plist")]
            if len(infos)!=1: raise ValueError("Invalid base IPA")
            info=infos[0]; app=info.rsplit("/",1)[0]
            plist=plistlib.loads(z.read(info))
            bundle_name = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", a.name).encode("ascii", "ignore").decode().lower())
            if not bundle_name or len(bundle_name)>100:
                raise ValueError("Game name must contain a valid English bundle identifier")
            plist["CFBundleIdentifier"]="com.ikiraplus-ps1."+bundle_name
            print("Bundle ID:", plist["CFBundleIdentifier"])
            plist["CFBundleDisplayName"]=a.name
            a.output.parent.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(a.output,"w",allowZip64=True) as out:
                for item in z.infolist():
                    if item.filename.startswith(app+"/BundledPSX/"): continue
                    if item.filename==info: out.writestr(item,plistlib.dumps(plist,fmt=plistlib.FMT_BINARY));continue
                    with z.open(item) as r,out.open(item,"w") as w: shutil.copyfileobj(r,w,1024*1024)
                for file in stage.iterdir():
                    out.write(file,app+"/BundledPSX/"+file.name,compress_type=zipfile.ZIP_DEFLATED,compresslevel=1)
        with zipfile.ZipFile(a.output) as z:
            bad=z.testzip()
            if bad: raise ValueError("Corrupt IPA member: "+bad)
    print("Packaged",a.output,a.output.stat().st_size)
if __name__=="__main__": main()
