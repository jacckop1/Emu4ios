#!/usr/bin/env python3
"""Package an authorized PSP ISO/CSO into an existing PSP-only IPA."""
import argparse, hashlib, os, pathlib, plistlib, re, shutil, stat, subprocess, tempfile, unicodedata, zipfile
from pathlib import Path, PurePosixPath

MAX_GAME=3*1024**3
MAX_IPA=2*1024**3-1
ALLOWED={".iso",".cso"}

def safe(name):
    p=PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name:
        raise ValueError("Unsafe archive member: "+name)
    return p

def choose(entries):
    candidates=[]
    for name,size,is_link in entries:
        p=safe(name)
        if is_link: raise ValueError("Archive contains a link")
        if p.suffix.lower() in ALLOWED and "__MACOSX" not in p.parts and not p.name.startswith("."):
            if not 0<size<=MAX_GAME: raise ValueError("Invalid game size")
            candidates.append(name)
    if len(candidates)!=1: raise ValueError("Expected exactly one PSP ISO/CSO, found "+str(candidates))
    return candidates[0]

def copy_limited(src,dest):
    count=0
    with dest.open("wb") as out:
        for block in iter(lambda:src.read(1024*1024),b""):
            count+=len(block)
            if count>MAX_GAME: raise ValueError("Game exceeds limit")
            out.write(block)
    if not count: raise ValueError("Empty game")

def extract(src,work):
    with src.open("rb") as f:
        magic=f.read(8)
    if zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            name=choose((i.filename,i.file_size,stat.S_ISLNK(i.external_attr>>16)) for i in z.infolist() if not i.is_dir())
            target=work/("game"+Path(name).suffix.lower())
            with z.open(name) as r: copy_limited(r,target)
    elif magic.startswith(b"7z\xbc\xaf\x27\x1c"):
        import py7zr
        with py7zr.SevenZipFile(src) as z:
            name=choose((i.filename,i.uncompressed,getattr(i,"is_symlink",False)) for i in z.list() if not i.is_directory)
            root=work/"extract"; root.mkdir()
            z.extract(path=root,targets=[name])
        p=root/name
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root.resolve()): raise ValueError("Invalid extracted game")
        target=work/("game"+p.suffix.lower());shutil.move(p,target)
    elif magic.startswith(b"Rar!\x1a\x07"):
        import rarfile
        with rarfile.RarFile(src) as z:
            name=choose((i.filename,i.file_size,i.is_symlink()) for i in z.infolist() if not i.is_dir())
        target=work/("game"+Path(name).suffix.lower())
        archive=work/"game.rar"
        os.link(src,archive)
        with subprocess.Popen(["unrar","p","-inul","-p-",str(archive),name],stdout=subprocess.PIPE) as proc:
            try: copy_limited(proc.stdout,target)
            except BaseException:
                proc.kill();raise
            if proc.wait()!=0: raise ValueError("UnRAR extraction failed")
    else:
        ext=".cso" if magic.startswith(b"CISO") else ".iso"
        target=work/("game"+ext)
        with src.open("rb") as f: copy_limited(f,target)
    if not 0<target.stat().st_size<=MAX_GAME: raise ValueError("Invalid extracted size")
    with target.open("rb") as f:
        if target.suffix==".cso":
            if f.read(4)!=b"CISO": raise ValueError("Invalid CSO header")
        else:
            f.seek(0x8000)
            pvd=f.read(2048)
            if pvd[:7]!=b"\x01CD001\x01": raise ValueError("Invalid ISO9660 header")
            f.seek(0)
            head=f.read(2*1024**2)
            if b"PSP_GAME" not in head and b"UMD_DATA.BIN" not in head and b"PSP GAME" not in head:
                raise ValueError("ISO has no PSP disc signature")
    return target

def package(base,archive,out,name):
    if not name.strip() or len(name)>100 or any(ord(c)<32 or c in "/\\:" for c in name): raise ValueError("Invalid game display name")
    slug=re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKD",name).encode("ascii","ignore").decode().lower())
    if not slug or len(slug)>100: raise ValueError("Invalid bundle slug")
    bundle="com.ikiraplus-psp."+slug
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        work=Path(td); game=extract(archive,work)
        h=hashlib.sha256()
        with game.open("rb") as f:
            for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
        tmp=work/"output.ipa"
        with zipfile.ZipFile(base) as z:
            infos=[n for n in z.namelist() if n.startswith("Payload/") and n.count("/")==2 and n.endswith(".app/Info.plist")]
            if len(infos)!=1: raise ValueError("Invalid base")
            info=infos[0];app=info.rsplit("/",1)[0]
            for required in [app+"/Frameworks/PPSSPP.framework/PPSSPP",app+"/CoreAssets/PPSSPP/compat.ini"]:
                if required not in z.namelist():raise ValueError("PSP base missing "+required)
            if any("/PCSXReARMed.framework/" in n for n in z.namelist()):raise ValueError("Not a PSP-only base")
            plist=plistlib.loads(z.read(info))
            plist["CFBundleIdentifier"]=bundle
            plist["CFBundleDisplayName"]=name
            with zipfile.ZipFile(tmp,"w",allowZip64=True) as w:
                for item in z.infolist():
                    if item.filename.startswith(app+"/BundledPSP/"):continue
                    if item.filename==info:
                        w.writestr(item,plistlib.dumps(plist,fmt=plistlib.FMT_BINARY));continue
                    with z.open(item) as r,w.open(item,"w",force_zip64=True) as dst:shutil.copyfileobj(r,dst,1024*1024)
                prefix=app+"/BundledPSP/"
                w.write(game,prefix+name+game.suffix,compress_type=zipfile.ZIP_DEFLATED,compresslevel=1)
                w.writestr(prefix+"pack-id.txt",h.hexdigest())
        if tmp.stat().st_size>MAX_IPA:raise ValueError("IPA exceeds GitHub release asset limit (2 GiB)")
        with zipfile.ZipFile(tmp) as z:
            if z.testzip():raise ValueError("Corrupt IPA")
            if plistlib.loads(z.read(info))["CFBundleIdentifier"]!=bundle:raise ValueError("Bundle ID mismatch")
        tmp.replace(out)
    print("Bundle ID:",bundle)
    print("Packaged",out,out.stat().st_size)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("base",type=Path);p.add_argument("archive",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--name",required=True)
    a=p.parse_args()
    package(a.base,a.archive,a.output,a.name)
if __name__=="__main__":main()
