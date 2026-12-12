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
replace(p,'@AppStorage("psxOverlayStyle") private var overlayStyle: PSXOverlayStyle = .duckstation','@AppStorage("pspOverlayStyleV2") private var overlayStyle: PSXOverlayStyle = .provenance',1)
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


# User-approved PPSSPP-inspired reference: a real touch overlay, not a screenshot.
p="App/Sources/Theme/ControllerLayouts.swift"
replace(p,"    // MARK: Portrait — screen on top, controls underneath",'''    static func referencePSP() -> ControllerSkin {
        var skin = standard(for: .psp)
        var controls: [ButtonSpec] = []
        func add(_ input: ControlInput, _ x: Double, _ y: Double, _ w: Double, _ h: Double) {
            controls.append(ButtonSpec(input: input, frame: NormRect(x:x,y:y,w:w,h:h)))
        }
        add(.l, 0.018, 0.05, 0.148, 0.078)
        add(.r, 0.834, 0.05, 0.148, 0.078)
        add(.dpad, 0.027, 0.251, 0.178, 0.310)
        add(.leftStick, 0.030, 0.645, 0.154, 0.278)
        add(.triangle, 0.843, 0.503, 0.074, 0.132)
        add(.square, 0.779, 0.619, 0.074, 0.132)
        add(.circle, 0.906, 0.619, 0.074, 0.132)
        add(.cross, 0.843, 0.735, 0.074, 0.132)
        add(.select, 0.332, 0.862, 0.104, 0.063)
        add(.menu, 0.466, 0.856, 0.068, 0.075)
        add(.start, 0.566, 0.862, 0.104, 0.063)
        skin.landscape = ControllerLayout(screen: skin.landscape.screen, buttons: controls)
        return skin
    }

    // MARK: Portrait — screen on top, controls underneath''',1)
p="App/Sources/Views/GameView.swift"
replace(p,"private static let pspSkin = ControllerSkin.standard(for: .psp)","private static let pspSkin = ControllerSkin.standard(for: .psp)\n    private static let referenceSkin = ControllerSkin.referencePSP()",1)
replace(p,"let skin = Self.pspSkin","let skin = overlayStyle == .provenance ? Self.referenceSkin : Self.pspSkin",1)
p="App/Sources/Views/PauseMenuView.swift"
replace(p,"private static let previewSkin = ControllerSkin.standard(for: .psp)","private static let previewSkin = ControllerSkin.standard(for: .psp)\n    private static let referencePreview = ControllerSkin.referencePSP()\n    private var selectedPreview: ControllerSkin { overlayStyle == .provenance ? Self.referencePreview : Self.previewSkin }",1)
replace(p,"ControllerOverlay(layout: Self.previewSkin.landscape, skin: Self.previewSkin,","ControllerOverlay(layout: selectedPreview.landscape, skin: selectedPreview,",1)
p="App/Sources/Controller/ControllerOverlayView.swift"
replace(p,'case .provenance: return "PSP Minimal"','case .provenance: return "PPSSPP Glass"',1)
replace(p,'case .provenance: return "Minimal glyphs · clean capsule shoulders"','case .provenance: return "Translucent classic PSP buttons · large analog · centered Start and Select"',1)
replace(p,"        guard r.width > 5, r.height > 5 else { return }\n        ctx.saveGState()","        guard r.width > 5, r.height > 5 else { return }\n        if style == .provenance { drawPSPGlass(spec, in: r, pressedMask: pressedMask, context: ctx, stick: stick); return }\n        ctx.saveGState()",1)
replace(p,"    /// `scale` shrinks labels and borders for small previews (1 = real size).",'''    // Dedicated live vector renderer matching the approved reference.
    static func drawPSPGlass(_ spec: ButtonSpec, in r: CGRect, pressedMask: UInt32?, context ctx: CGContext, stick: CGPoint) {
        ctx.saveGState()
        defer { ctx.restoreGState() }
        let unit = min(r.width,r.height)
        let active = pressedMask != nil
        let white = UIColor.white
        func outline(_ p: UIBezierPath, _ width: CGFloat, _ down: Bool = false) {
            p.lineJoinStyle = .round; p.lineCapStyle = .round
            white.withAlphaComponent(down ? 1 : 0.94).setStroke()
            p.lineWidth = width
            p.stroke()
        }
        func glass(_ p: UIBezierPath, _ rect: CGRect, _ down: Bool = false, ring: Bool = false) {
            ctx.saveGState()
            p.addClip()
            let colors = [UIColor.white.withAlphaComponent(down ? 0.68 : (ring ? 0.14 : 0.40)).cgColor,
                          UIColor(white:0.72,alpha:down ? 0.54 : (ring ? 0.06 : 0.25)).cgColor,
                          UIColor.white.withAlphaComponent(down ? 0.66 : (ring ? 0.17 : 0.38)).cgColor] as CFArray
            if let gradient = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: colors, locations: [0,0.5,1]) {
                ctx.drawLinearGradient(gradient,start:CGPoint(x:rect.midX,y:rect.minY),end:CGPoint(x:rect.midX,y:rect.maxY),options:[])
            }
            ctx.restoreGState()
            outline(p,max(1,unit*0.017),down)
        }
        func label(_ text: String, _ rect: CGRect, _ size: CGFloat) {
            let a = NSAttributedString(string:text,attributes:[.font:UIFont.systemFont(ofSize:size,weight:.medium),.foregroundColor:white])
            let s=a.size()
            a.draw(at:CGPoint(x:rect.midX-s.width/2,y:rect.midY-s.height/2))
        }
        func triangle(_ cx: CGFloat,_ cy: CGFloat,_ size: CGFloat) -> UIBezierPath {
            let p=UIBezierPath()
            p.move(to:CGPoint(x:cx,y:cy-size))
            p.addLine(to:CGPoint(x:cx+size,y:cy+size*0.72))
            p.addLine(to:CGPoint(x:cx-size,y:cy+size*0.72));p.close()
            return p
        }
        if spec.input.isDirectional {
            let u=unit/2
            let arms:[(CGFloat,UInt32)]=[(0,RetroPad.up),(.pi/2,RetroPad.right),(.pi,RetroPad.down),(-.pi/2,RetroPad.left)]
            for (angle,bit) in arms {
                ctx.saveGState()
                ctx.translateBy(x:r.midX,y:r.midY);ctx.rotate(by:angle)
                let a=u*0.31,b=u*0.98,c=u*0.42,tip=u*0.12,k=u*0.07
                let p=UIBezierPath()
                p.move(to:CGPoint(x:-a+k,y:-b));p.addLine(to:CGPoint(x:a-k,y:-b))
                p.addQuadCurve(to:CGPoint(x:a,y:-b+k),controlPoint:CGPoint(x:a,y:-b))
                p.addLine(to:CGPoint(x:a,y:-c));p.addLine(to:CGPoint(x:k,y:-tip-k))
                p.addQuadCurve(to:CGPoint(x:-k,y:-tip-k),controlPoint:CGPoint(x:0,y:-tip+k*0.3))
                p.addLine(to:CGPoint(x:-a,y:-c));p.addLine(to:CGPoint(x:-a,y:-b+k))
                p.addQuadCurve(to:CGPoint(x:-a+k,y:-b),controlPoint:CGPoint(x:-a,y:-b));p.close()
                let down=(pressedMask ?? 0)&bit != 0
                glass(p,p.bounds,down)
                outline(triangle(0,-u*0.69,u*0.12),max(1.5,u*0.028),down)
                ctx.restoreGState()
            }
            return
        }
        if spec.input.isStick {
            let radius=unit*0.48
            let outer=CGRect(x:r.midX-radius,y:r.midY-radius,width:radius*2,height:radius*2)
            glass(UIBezierPath(ovalIn:outer),outer,active,ring:true)
            let knob=radius*0.60
            let x=r.midX+stick.x*radius*0.36,y=r.midY+stick.y*radius*0.36
            let inner=CGRect(x:x-knob,y:y-knob,width:knob*2,height:knob*2)
            glass(UIBezierPath(ovalIn:inner),inner,active)
            return
        }
        if [.triangle,.square,.circle,.cross].contains(spec.input) {
            let side=unit*0.96
            let b=CGRect(x:r.midX-side/2,y:r.midY-side/2,width:side,height:side)
            glass(UIBezierPath(ovalIn:b),b,active)
            let g=side*0.23,x=r.midX,y=r.midY
            let p=UIBezierPath()
            switch spec.input {
            case .triangle: p.append(triangle(x,y,g*1.12))
            case .square: p.append(UIBezierPath(rect:CGRect(x:x-g,y:y-g,width:g*2,height:g*2)))
            case .circle: p.append(UIBezierPath(ovalIn:CGRect(x:x-g,y:y-g,width:g*2,height:g*2)))
            case .cross:
                p.move(to:CGPoint(x:x-g,y:y-g));p.addLine(to:CGPoint(x:x+g,y:y+g))
                p.move(to:CGPoint(x:x+g,y:y-g));p.addLine(to:CGPoint(x:x-g,y:y+g))
            default: break
            }
            outline(p,max(2,side*0.05),active)
            return
        }
        let b=r.insetBy(dx:1,dy:1)
        if spec.input == .l || spec.input == .r {
            let p=UIBezierPath()
            let w=b.width,h=b.height
            ctx.saveGState()
            ctx.translateBy(x:spec.input == .r ? b.maxX : b.minX,y:b.minY)
            if spec.input == .r { ctx.scaleBy(x:-1,y:1) }
            p.move(to:CGPoint(x:0,y:h*0.90))
            p.addQuadCurve(to:CGPoint(x:w*0.30,y:0),controlPoint:CGPoint(x:w*0.10,y:0))
            p.addLine(to:CGPoint(x:w*0.94,y:0))
            p.addQuadCurve(to:CGPoint(x:w,y:h*0.17),controlPoint:CGPoint(x:w,y:0))
            p.addLine(to:CGPoint(x:w,y:h*0.83))
            p.addQuadCurve(to:CGPoint(x:w*0.94,y:h),controlPoint:CGPoint(x:w,y:h))
            p.addLine(to:CGPoint(x:w*0.02,y:h))
            p.addQuadCurve(to:CGPoint(x:0,y:h*0.90),controlPoint:CGPoint(x:-w*0.01,y:h))
            p.close()
            glass(p,CGRect(x:0,y:0,width:w,height:h),active)
            ctx.restoreGState()
            label(spec.input == .l ? "L" : "R",b,b.height*0.70)
            return
        }
        glass(UIBezierPath(roundedRect:b,cornerRadius:b.height*0.23),b,active)
        if spec.input == .menu {
            let size=b.height*0.25
            ctx.saveGState();ctx.translateBy(x:b.midX,y:b.midY);ctx.rotate(by:.pi/9)
            white.setFill()
            for _ in 0..<4 {
                let tile=UIBezierPath()
                tile.move(to:CGPoint(x:-size*0.42,y:-size*1.55))
                tile.addLine(to:CGPoint(x:size*0.42,y:-size*1.55))
                tile.addLine(to:CGPoint(x:size*0.64,y:-size*0.43))
                tile.addLine(to:CGPoint(x:0,y:-size*0.16))
                tile.addLine(to:CGPoint(x:-size*0.64,y:-size*0.43));tile.close();tile.fill()
                ctx.rotate(by:.pi/2)
            }
            ctx.restoreGState()
        } else {
            label(spec.displayLabel,b,min(b.height*0.58,b.width/CGFloat(max(2,spec.displayLabel.count))*1.30))
        }
    }

    /// `scale` shrinks labels and borders for small previews (1 = real size).''',1)


# PSP-only live layout editor. Copy the source only into the isolated build checkout.
shutil.copyfile("scripts/psp/PSPControlEditor.swift","App/Sources/Views/PSPControlEditor.swift")
p="App/Sources/Theme/ControllerSkin.swift"
replace(p,"    var dpadDiagonals: Bool = true","    var dpadDiagonals: Bool = true\n    var pspDirection: UInt32? = nil",1)
p="App/Sources/Controller/ControllerOverlayView.swift"
replace(p,"if let current, current.input.isDirectional, began == false {","if let current, current.input.isDirectional, current.pspDirection == nil, began == false {",1)
replace(p,"let mask = dpadMask(for: target, at: point)","let mask = target.pspDirection ?? dpadMask(for: target, at: point)",1)
replace(p,"            if let overlayStyle {\n                ButtonRenderer.drawPSXOverlay","            if let overlayStyle, spec.pspDirection != nil {\n                ButtonRenderer.drawPSPDetachedDirection(spec, in: frame(of: spec), pressedMask: pressed[spec.id], style: overlayStyle, context: ctx)\n            } else if let overlayStyle {\n                ButtonRenderer.drawPSXOverlay",1)
p="App/Sources/Views/GameView.swift"
replace(p,"    @State private var editingLayout = false","    @State private var editingLayout = false\n    @ObservedObject private var pspLayouts = PSPControlLayouts.shared",1)
replace(p,"let layout = skin.layout(landscape: isLandscape)","let originalLayout = skin.layout(landscape: isLandscape)\n            let layout = isLandscape ? pspLayouts.layout(for: overlayStyle, base: originalLayout) : originalLayout",1)
p="App/Sources/Views/PauseMenuView.swift"
replace(p,"    @State private var saveFailure = false","    @State private var saveFailure = false\n    @State private var editingPSPControls = false\n    @ObservedObject private var pspLayouts = PSPControlLayouts.shared",1)
replace(p,"ForEach(PSXOverlayStyle.allCases) { option in","ForEach(PSPControlLayouts.styles) { option in",1)
replace(p,"ControllerOverlay(layout: selectedPreview.landscape, skin: selectedPreview,","ControllerOverlay(layout: pspLayouts.layout(for: overlayStyle, base: selectedPreview.landscape), skin: selectedPreview,",1)
replace(p,"                        ZStack {\n                            LinearGradient(colors:","                        HStack(spacing: 12) {\n                        ZStack {\n                            LinearGradient(colors:",1)
replace(p,"                        .frame(maxWidth: .infinity)\n                        Text(overlayStyle.description)","                        .frame(maxWidth: .infinity)\n                        Button { editingPSPControls = true } label: {\n                            Label(\"Edit\", systemImage: \"slider.horizontal.3\").font(.subheadline.weight(.semibold))\n                        }\n                        .buttonStyle(.borderedProminent)\n                        }\n                        Text(overlayStyle.description)",1)
replace(p,"                        session.isMenuOpen = false\n                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.45) { onEditLayout() }","                        editingPSPControls = true",1)
replace(p,"            .navigationTitle(session.game.title)","            .fullScreenCover(isPresented: $editingPSPControls) {\n                PSPControlEditor(style: overlayStyle, opacity: overlayOpacity)\n            }\n            .navigationTitle(session.game.title)",1)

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
