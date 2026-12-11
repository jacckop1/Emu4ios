#!/usr/bin/env python3
"""Prepare the isolated PSP build in the Actions checkout (never modify PS1 on main)."""
from pathlib import Path
import json, re, shutil

def replace(path, old, new, count=None):
    p=Path(path); s=p.read_text()
    n=s.count(old)
    if not n or (count is not None and n!=count):
        raise RuntimeError(f"{path}: expected {count or 'at least one'} match, found {n}: {old}")
    p.write_text(s.replace(old,new))

p="project.yml"
replace(p,"Vendor/Cores/PCSXReARMed.xcframework","Vendor/Cores/PPSSPP.xcframework",1)
replace(p,"net.ikiraplus.psxlite","net.ikiraplus.psplite",1)
replace(p,"Kira PSX Lite","Kira PSP Lite",1)
replace(p,"      - path: App/Resources\n","      - path: App/Resources\n      - path: App/CoreAssets\n        type: folder\n",1)
# Keep KIRA_PS1_ONLY: the existing C bridge uses this flag to stub unused mGBA.
p="App/Sources/Models/GameSystem.swift"
replace(p,"var isEnabled: Bool { self == .ps1 && isAvailable }","var isEnabled: Bool { self == .psp && isAvailable }",1)
replace(p,'var isAvailable: Bool { self == .ps1 && CoreRegistry.isAvailable("PCSXReARMed") }','var isAvailable: Bool { self == .psp && CoreRegistry.isAvailable("PPSSPP") }',1)
replace(p,"[.psp, .n64, .jaguar, .c64, .amiga, .dos, .doom].contains(self)","[.n64, .jaguar, .c64, .amiga, .dos, .doom].contains(self)",1)
replace(p,'static var allExtensions: [String] { ["cue", "bin", "chd", "iso", "img", "pbp", "m3u", "ccd", "exe", "zip"] }','static var allExtensions: [String] { ["iso", "cso", "zip"] }',1)
replace(p,'"ppsspp_internal_resolution": "960x544"','"ppsspp_internal_resolution": "480x272"',1)
p="App/Sources/Emu4iosApp.swift"
replace(p,"guard game.system == .ps1, playing == nil else { return }","guard game.system == .psp, playing == nil else { return }",1)
p="App/Sources/Library/GameLibrary.swift"
replace(p,"installBundledPS1","installBundledPSP",2)
replace(p,"BundledPSX","BundledPSP",1)
replace(p,"KiraPSX.bundle.","KiraPSP.bundle.",1)
replace(p,'["cue", "bin", "chd", "iso", "img", "pbp", "m3u", "ccd", "exe", "sub"]','["iso", "cso"]',1)
replace(p,'["cue", "chd", "iso", "img", "pbp", "m3u", "ccd", "exe", "bin"]','["iso", "cso"]',1)
replace(p,"system: .ps1","system: .psp")
replace(p,"== .ps1","== .psp")
p="App/Sources/Library/SystemDetector.swift"
replace(p,"return [.ps1]","return [.psp]",1)
replace(p,'case "iso", "img": return detectDisc(url, defaultSystem: .ps1)','case "iso": return detectDisc(url, defaultSystem: .psp)\n        case "img": return detectDisc(url, defaultSystem: .ps1)',1)
# Use PSP's existing widescreen layout, D-pad, analog, L/R and face buttons.
# Build device slice only: the released IPA is never used on a simulator.
p="scripts/build-core.sh"
replace(p,"  build_cmake sim iphonesimulator\n","",1)
replace(p,'  -framework "$WORK/fw-sim/$FW.framework" \\\n',"",1)
# Record only the actual embedded core and preserve the folder structure.
Path("App/Resources/cores-available.json").write_text(json.dumps(["PPSSPP"]))
assets=Path("Vendor/Cores/PPSSPP.assets")
if assets.exists():
    out=Path("App/CoreAssets/PPSSPP")
    if out.exists(): shutil.rmtree(out)
    shutil.copytree(assets,out)
print("Prepared PSP-only build, without touching checked-in PS1 files.")
