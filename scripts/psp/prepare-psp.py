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

# PSP gameplay and every style preview must use the PSP layout, not the PS1 override.
p="App/Sources/Views/GameView.swift"
replace(p,"private static let ps1Skin = ControllerSkin.standard(for: .ps1)","private static let pspSkin = ControllerSkin.standard(for: .psp)",1)
replace(p,"let skin = Self.ps1Skin","let skin = Self.pspSkin",1)
replace(p,'@AppStorage("psxOverlayOpacity")','@AppStorage("pspOverlayOpacity")',1)
replace(p,'@AppStorage("psxOverlayStyle") private var overlayStyle: PSXOverlayStyle = .duckstation','@AppStorage("pspOverlayStyle") private var overlayStyle: PSXOverlayStyle = .ppsspp',1)
p="App/Sources/Views/PauseMenuView.swift"
replace(p,"private static let previewSkin = ControllerSkin.standard(for: .ps1)","private static let previewSkin = ControllerSkin.standard(for: .psp)",1)
# All visual presets retain distinctive strokes but use PSP-specific naming.
p="App/Sources/Controller/ControllerOverlayView.swift"
replace(p,'case .duckstation: return "DuckStation"','case .duckstation: return "PSP Classic"',1)
replace(p,'case .retroarch: return "RetroArch"','case .retroarch: return "PSP Rounded"',1)
replace(p,'case .epsxe: return "ePSXe"','case .epsxe: return "PSP Angular"',1)
replace(p,'case .provenance: return "Provenance"','case .provenance: return "PSP Minimal"',1)
replace(p,"style: overlayStyle, context: ctx)","style: overlayStyle, context: ctx, stick: stickOffsets[spec.id] ?? .zero)",1)
replace(p,"style: PSXOverlayStyle, context ctx: CGContext) {","style: PSXOverlayStyle, context ctx: CGContext, stick: CGPoint = .zero) {",1)
replace(p,"        // The D-pad still uses the original single touch region, preserving diagonals.",'''        // PSP has one analog nub. Draw its actual displacement in every overlay style.
        if spec.input.isStick {
            let radius = unit * 0.44
            let center = CGPoint(x: r.midX, y: r.midY)
            let outer = CGRect(x: center.x-radius, y: center.y-radius, width: radius*2, height: radius*2)
            if style == .retroarch {
                stroke(rounded(outer, radius: radius*0.48), width: line, active: down)
            } else if style == .epsxe {
                stroke(chamfer(outer, cut: radius*0.38), width: line, active: down)
            } else {
                stroke(UIBezierPath(ovalIn: outer), width: line, active: down)
            }
            let travel = radius * 0.42
            let knob = radius * 0.48
            let x = center.x + stick.x * travel
            let y = center.y + stick.y * travel
            let inner = CGRect(x:x-knob,y:y-knob,width:knob*2,height:knob*2)
            stroke(UIBezierPath(ovalIn: inner), width: line * 1.4, active: down)
            if style != .provenance {
                stroke(UIBezierPath(ovalIn: inner.insetBy(dx: knob*0.35,dy: knob*0.35)), width: line*0.7, active: down)
            }
            return
        }
        // The D-pad still uses the original single touch region, preserving diagonals.''',1)
# PSP does not support rewind.
p="App/Sources/Theme/ControllerLayouts.swift"
replace(p,"        return ControllerLayout(screen: screen, buttons: buttons)","        if system == .psp { buttons.removeAll { $0.input == .rewind } }\n        return ControllerLayout(screen: screen, buttons: buttons)",2)
assert "ControllerSkin.standard(for: .psp)" in Path("App/Sources/Views/GameView.swift").read_text()
assert "ControllerSkin.standard(for: .psp)" in Path("App/Sources/Views/PauseMenuView.swift").read_text()
assert "stick: stickOffsets[spec.id] ?? .zero" in Path("App/Sources/Controller/ControllerOverlayView.swift").read_text()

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
