import SwiftUI
import UIKit

// PSP-only: independent, persistent landscape layouts for each of the five styles.
final class PSPControlLayouts: ObservableObject {
    static let shared = PSPControlLayouts()
    static let standardSkin = ControllerSkin.standard(for: .psp)
    static let glassSkin = ControllerSkin.referencePSP()
    static let styles: [PSXOverlayStyle] = [.provenance, .ppsspp, .duckstation, .retroarch, .epsxe]
    private let storageKey = "KiraPSP.controllerLayouts.v1"
    @Published private(set) var saved: [String: [ButtonSpec]] = [:]

    private init() {
        if let data = UserDefaults.standard.data(forKey: storageKey),
           let decoded = try? JSONDecoder().decode([String: [ButtonSpec]].self, from: data) {
            saved = decoded
        }
    }

    static func skin(for style: PSXOverlayStyle) -> ControllerSkin {
        style == .provenance ? glassSkin : standardSkin
    }

    func layout(for style: PSXOverlayStyle, base: ControllerLayout) -> ControllerLayout {
        var result = base
        if let buttons = saved[style.rawValue] { result.buttons = buttons }
        return result
    }

    func save(_ buttons: [ButtonSpec], for style: PSXOverlayStyle) {
        saved[style.rawValue] = buttons
        persist()
    }

    func resetAll() {
        saved = [:]
        persist()
    }

    private func persist() {
        if let data = try? JSONEncoder().encode(saved) { UserDefaults.standard.set(data, forKey: storageKey) }
    }
}

private enum PSPEditMode: String, CaseIterable, Identifiable {
    case groups = "Resize & Move Groups"
    case individual = "Move Individual Buttons"
    var id: String { rawValue }
}

private struct PSPSelection: Identifiable {
    let id: String
    let rect: CGRect
}

private enum PSPLayoutEditing {
    static func key(_ b: ButtonSpec, mode: PSPEditMode) -> String {
        if mode == .individual { return b.id }
        if b.input.isDirectional { return "dpad" }
        if [.triangle,.square,.circle,.cross].contains(b.input) { return "face" }
        if [.start,.select,.menu].contains(b.input) { return "center" }
        return b.input.rawValue
    }

    static func rect(_ b: ButtonSpec) -> CGRect {
        CGRect(x:b.frame.x,y:b.frame.y,width:b.frame.w,height:b.frame.h)
    }

    static func selections(_ buttons: [ButtonSpec], mode: PSPEditMode) -> [PSPSelection] {
        Dictionary(grouping: buttons.filter { !$0.hidden }, by: { key($0, mode: mode) })
            .map { (key, items) in PSPSelection(id:key,rect:items.reduce(CGRect.null) { $0.union(rect($1)) }) }
            .sorted { $0.id < $1.id }
    }

    // Only split the D-pad when entering individual editing. Group-only edits retain its
    // original continuous diagonal touch region and artwork.
    static func splitDirections(_ buttons: [ButtonSpec], style: PSXOverlayStyle, aspect: CGFloat) -> [ButtonSpec] {
        let ratio = max(1, aspect)
        return buttons.flatMap { b -> [ButtonSpec] in
            guard b.input == .dpad, b.pspDirection == nil else { return [b] }
            let f = rect(b)
            let side = min(f.width * ratio, f.height)
            let glass = style == .provenance
            let along = side * (glass ? 0.44 : 0.32)
            let across = side * (glass ? 0.31 : 0.32)
            let distance = side * (glass ? 0.275 : 0.32)
            let bits: [(UInt32,CGFloat,CGFloat)] = [(RetroPad.up,0,-1),(RetroPad.right,1,0),(RetroPad.down,0,1),(RetroPad.left,-1,0)]
            return bits.map { bit,dx,dy in
                var item = b
                item.id = b.id + "-" + String(bit)
                item.pspDirection = bit
                let w = (dx == 0 ? across : along) / ratio
                let h = dx == 0 ? along : across
                let x = f.midX + dx * distance / ratio - w/2
                let y = f.midY + dy * distance - h/2
                item.frame = NormRect(x:x,y:y,w:w,h:h)
                return item
            }
        }
    }

    static func transform(_ buttons: [ButtonSpec], key selected: String, mode: PSPEditMode,
                          dx: CGFloat, dy: CGFloat, scale proposed: CGFloat) -> [ButtonSpec] {
        guard let region = selections(buttons, mode: mode).first(where: { $0.id == selected })?.rect,
              region.width > 0, region.height > 0 else { return buttons }
        let selectedButtons = buttons.filter { key($0, mode: mode) == selected }
        let lower = selectedButtons.reduce(CGFloat(0.1)) { value,b in
            max(value, max(0.018/max(0.001,b.frame.w), 0.035/max(0.001,b.frame.h)))
        }
        let upper = min(0.98/region.width,0.98/region.height)
        let scale = mode == .individual ? 1 : max(min(lower,upper),min(upper,proposed))
        let newW = region.width*scale, newH = region.height*scale
        let cx = min(0.99-newW/2,max(0.01+newW/2,region.midX+dx))
        let cy = min(0.99-newH/2,max(0.01+newH/2,region.midY+dy))
        return buttons.map { b in
            guard key(b, mode: mode) == selected else { return b }
            var n = b
            let f = rect(b)
            n.frame = NormRect(x:cx+(f.midX-region.midX)*scale-f.width*scale/2,
                               y:cy+(f.midY-region.midY)*scale-f.height*scale/2,
                               w:f.width*scale,h:f.height*scale)
            return n
        }
    }
}

// Native recognizers allow simultaneous two-finger pinch and pan. They operate on
// normalized positions used by the actual game hit-test layer, not on a screenshot.
private struct PSPGestureSurface: UIViewRepresentable {
    let mode: PSPEditMode
    @Binding var buttons: [ButtonSpec]
    @Binding var selected: String?

    func makeCoordinator() -> Coordinator { Coordinator(self) }
    func makeUIView(context: Context) -> UIView {
        let view = UIView()
        view.backgroundColor = .clear
        view.isMultipleTouchEnabled = true
        let tap = UITapGestureRecognizer(target: context.coordinator, action: #selector(Coordinator.tap(_:)))
        let pan = UIPanGestureRecognizer(target: context.coordinator, action: #selector(Coordinator.pan(_:)))
        let pinch = UIPinchGestureRecognizer(target: context.coordinator, action: #selector(Coordinator.pinch(_:)))
        pan.maximumNumberOfTouches = 2
        for g in [tap as UIGestureRecognizer,pan as UIGestureRecognizer,pinch as UIGestureRecognizer] {
            g.delegate = context.coordinator
            view.addGestureRecognizer(g)
        }
        tap.require(toFail: pan)
        return view
    }
    func updateUIView(_ view: UIView, context: Context) {
        if context.coordinator.parent.mode != mode { context.coordinator.active = nil }
        context.coordinator.parent = self
    }

    final class Coordinator: NSObject, UIGestureRecognizerDelegate {
        var parent: PSPGestureSurface
        var active: String?
        private var panning = false
        private var pinching = false
        init(_ parent: PSPGestureSurface) { self.parent = parent }
        func gestureRecognizer(_ gestureRecognizer: UIGestureRecognizer,
                               shouldRecognizeSimultaneouslyWith otherGestureRecognizer: UIGestureRecognizer) -> Bool {
            (gestureRecognizer is UIPanGestureRecognizer && otherGestureRecognizer is UIPinchGestureRecognizer) ||
            (gestureRecognizer is UIPinchGestureRecognizer && otherGestureRecognizer is UIPanGestureRecognizer)
        }
        func gestureRecognizerShouldBegin(_ gestureRecognizer: UIGestureRecognizer) -> Bool {
            if gestureRecognizer is UIPinchGestureRecognizer { return parent.mode == .groups }
            return true
        }
        private func hit(_ g: UIGestureRecognizer) -> String? {
            guard let v = g.view, v.bounds.width > 0, v.bounds.height > 0 else { return nil }
            let p = g.location(in:v)
            let point = CGPoint(x:p.x/v.bounds.width,y:p.y/v.bounds.height)
            let regions = PSPLayoutEditing.selections(parent.buttons, mode:parent.mode)
            return regions.filter { $0.rect.insetBy(dx:-12/v.bounds.width,dy:-12/v.bounds.height).contains(point) }
                .min { a,b in
                    let ai = a.rect.contains(point), bi = b.rect.contains(point)
                    if ai != bi { return ai }
                    return hypot((a.rect.midX-point.x)*v.bounds.width,(a.rect.midY-point.y)*v.bounds.height) <
                           hypot((b.rect.midX-point.x)*v.bounds.width,(b.rect.midY-point.y)*v.bounds.height)
                }?.id
        }
        @objc func tap(_ g: UITapGestureRecognizer) {
            if g.state == .ended { parent.selected = hit(g) }
        }
        @objc func pan(_ g: UIPanGestureRecognizer) {
            guard let v = g.view, v.bounds.width > 0, v.bounds.height > 0 else { return }
            if g.state == .began {
                panning = true
                if !pinching { active = hit(g); parent.selected = active }
                g.setTranslation(.zero,in:v)
            } else if g.state == .changed {
                let d = g.translation(in:v)
                g.setTranslation(.zero,in:v)
                if let active {
                    parent.buttons = PSPLayoutEditing.transform(parent.buttons,key:active,mode:parent.mode,
                        dx:d.x/v.bounds.width,dy:d.y/v.bounds.height,scale:1)
                }
            } else if g.state == .ended || g.state == .cancelled || g.state == .failed {
                panning = false
                if !pinching { active = nil }
            }
        }
        @objc func pinch(_ g: UIPinchGestureRecognizer) {
            if g.state == .began {
                pinching = true
                if !panning || active == nil { active = hit(g) ?? parent.selected; parent.selected = active }
                g.scale = 1
            } else if g.state == .changed {
                let s = g.scale
                g.scale = 1
                if let active {
                    parent.buttons = PSPLayoutEditing.transform(parent.buttons,key:active,mode:.groups,dx:0,dy:0,scale:s)
                }
            } else if g.state == .ended || g.state == .cancelled || g.state == .failed {
                pinching = false
                if !panning { active = nil }
            }
        }
    }
}

struct PSPControlEditor: View {
    let style: PSXOverlayStyle
    let opacity: Double
    @Environment(\.dismiss) private var dismiss
    @State private var buttons: [ButtonSpec]
    @State private var mode: PSPEditMode = .groups
    @State private var selected: String?
    @State private var resetAll = false
    @State private var confirmCopy = false
    private let base: ControllerSkin

    init(style: PSXOverlayStyle, opacity: Double) {
        self.style = style
        self.opacity = opacity
        let base = PSPControlLayouts.skin(for:style)
        self.base = base
        _buttons = State(initialValue:PSPControlLayouts.shared.layout(for:style,base:base.landscape).buttons)
    }

    private var preview: ControllerLayout {
        var layout = base.landscape
        layout.buttons = buttons
        return layout
    }

    var body: some View {
        NavigationStack {
            VStack(spacing:6) {
                Picker("Editing mode",selection:$mode) {
                    ForEach(PSPEditMode.allCases) { Text($0.rawValue).tag($0) }
                }
                .pickerStyle(.segmented)
                .onChange(of:mode) { _, value in
                    selected = nil
                    if value == .individual { buttons = PSPLayoutEditing.splitDirections(buttons,style:style,aspect:2.17) }
                }
                Text(mode == .groups ? "Drag a group · pinch with two fingers to resize" : "Drag any single button or directional arrow")
                    .font(.caption).foregroundStyle(.secondary)
                GeometryReader { geo in
                    let w = min(geo.size.width,geo.size.height*2.17)
                    let size = CGSize(width:w,height:w/2.17)
                    ZStack(alignment:.topLeading) {
                        LinearGradient(colors:[Color(red:0.16,green:0.30,blue:0.40),Color(red:0.08,green:0.10,blue:0.15)],startPoint:.topLeading,endPoint:.bottomTrailing)
                        ControllerOverlay(layout:preview,skin:base,actions:ControllerActions(),overlayStyle:style,overlayOpacity:max(0.35,opacity))
                            .allowsHitTesting(false)
                        ForEach(PSPLayoutEditing.selections(buttons,mode:mode)) { item in
                            let r = item.rect
                            RoundedRectangle(cornerRadius:5)
                                .strokeBorder(selected == item.id ? Color.cyan : Color.white.opacity(0.20),
                                              style:StrokeStyle(lineWidth:selected == item.id ? 2 : 1,dash:selected == item.id ? [] : [4,4]))
                                .frame(width:r.width*size.width,height:r.height*size.height)
                                .position(x:r.midX*size.width,y:r.midY*size.height)
                                .allowsHitTesting(false)
                        }
                        PSPGestureSurface(mode:mode,buttons:$buttons,selected:$selected)
                    }
                    .frame(width:size.width,height:size.height)
                    .clipShape(RoundedRectangle(cornerRadius:12))
                    .frame(maxWidth:.infinity,maxHeight:.infinity)
                }
            }
            .padding(.horizontal,12)
            .padding(.bottom,6)
            .navigationTitle("Edit · " + style.title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement:.topBarLeading) { Button("Cancel") { dismiss() } }
                ToolbarItemGroup(placement:.topBarTrailing) {
                    Menu {
                        Button("Reset Current Style") { buttons = base.landscape.buttons; mode = .groups; selected = nil }
                        Button("Copy Layout to All Styles") { confirmCopy = true }
                        Button("Reset All Styles",role:.destructive) { resetAll = true }
                    } label: { Image(systemName:"ellipsis.circle") }
                    Button("Done") { PSPControlLayouts.shared.save(buttons,for:style); dismiss() }.bold()
                }
            }
            .confirmationDialog("Copy this layout to every style?",isPresented:$confirmCopy,titleVisibility:.visible) {
                Button("Copy to All") {
                    for item in PSPControlLayouts.styles { PSPControlLayouts.shared.save(buttons,for:item) }
                    dismiss()
                }
            }
            .confirmationDialog("Reset all saved controller layouts?",isPresented:$resetAll,titleVisibility:.visible) {
                Button("Reset All",role:.destructive) {
                    PSPControlLayouts.shared.resetAll()
                    buttons = base.landscape.buttons; mode = .groups; selected = nil
                }
            }
        }
        .statusBarHidden()
        .persistentSystemOverlays(.hidden)
    }
}

// Render a detached direction in the selected preset; the gameplay mask remains
// the original RetroPad direction. Each arrow now has its own real touch target.
extension ButtonRenderer {
    static func drawPSPDetachedDirection(_ spec: ButtonSpec, in rect: CGRect, pressedMask: UInt32?, style: PSXOverlayStyle, context ctx: CGContext) {
        guard let bit = spec.pspDirection else { return }
        let horizontal = bit == RetroPad.left || bit == RetroPad.right
        let angle: CGFloat = bit == RetroPad.right ? .pi/2 : bit == RetroPad.down ? .pi : bit == RetroPad.left ? -.pi/2 : 0
        ctx.saveGState()
        defer { ctx.restoreGState() }
        ctx.translateBy(x:rect.midX,y:rect.midY);ctx.rotate(by:angle)
        let w = (horizontal ? rect.height : rect.width)*0.91
        let h = (horizontal ? rect.width : rect.height)*0.94
        let r = CGRect(x:-w/2,y:-h/2,width:w,height:h)
        let active = (pressedMask ?? 0) != 0
        let line = max(1,min(2,min(w,h)*0.075))
        let color = active && style != .provenance ? UIColor(red:0.53,green:0.93,blue:1,alpha:1) : UIColor.white
        let p = UIBezierPath()
        if style == .provenance || style == .ppsspp {
            let k = min(w,h)*0.09
            p.move(to:CGPoint(x:r.minX+k,y:r.minY))
            p.addLine(to:CGPoint(x:r.maxX-k,y:r.minY))
            p.addQuadCurve(to:CGPoint(x:r.maxX,y:r.minY+k),controlPoint:CGPoint(x:r.maxX,y:r.minY))
            p.addLine(to:CGPoint(x:r.maxX,y:r.maxY-h*0.32))
            p.addLine(to:CGPoint(x:k,y:r.maxY-k))
            p.addQuadCurve(to:CGPoint(x:-k,y:r.maxY-k),controlPoint:CGPoint(x:0,y:r.maxY+k*0.2))
            p.addLine(to:CGPoint(x:r.minX,y:r.maxY-h*0.32))
            p.addLine(to:CGPoint(x:r.minX,y:r.minY+k))
            p.addQuadCurve(to:CGPoint(x:r.minX+k,y:r.minY),controlPoint:CGPoint(x:r.minX,y:r.minY));p.close()
        } else if style == .epsxe {
            let k=min(w,h)*0.20
            for (i,pt) in [CGPoint(x:r.minX+k,y:r.minY),CGPoint(x:r.maxX-k,y:r.minY),CGPoint(x:r.maxX,y:r.minY+k),CGPoint(x:r.maxX,y:r.maxY-k),CGPoint(x:r.maxX-k,y:r.maxY),CGPoint(x:r.minX+k,y:r.maxY),CGPoint(x:r.minX,y:r.maxY-k),CGPoint(x:r.minX,y:r.minY+k)].enumerated() {
                if i == 0 { p.move(to:pt) } else { p.addLine(to:pt) }
            }
            p.close()
        } else {
            p.append(UIBezierPath(roundedRect:r,cornerRadius:min(w,h)*0.22))
        }
        if style == .provenance {
            ctx.saveGState();p.addClip()
            let colors = [UIColor.white.withAlphaComponent(active ? 0.68 : 0.40).cgColor,UIColor(white:0.72,alpha:active ? 0.54 : 0.25).cgColor,UIColor.white.withAlphaComponent(active ? 0.66 : 0.38).cgColor] as CFArray
            if let gradient = CGGradient(colorsSpace:CGColorSpaceCreateDeviceRGB(),colors:colors,locations:[0,0.5,1]) {
                ctx.drawLinearGradient(gradient,start:CGPoint(x:0,y:r.minY),end:CGPoint(x:0,y:r.maxY),options:[])
            }
            ctx.restoreGState()
        }
        color.setStroke();p.lineWidth=line;p.lineJoinStyle = .round;p.stroke()
        let k=min(w,h)*0.20
        let y = style == .provenance || style == .ppsspp ? -h*0.13 : 0
        let arrow=UIBezierPath()
        arrow.move(to:CGPoint(x:-k,y:y+k*0.5));arrow.addLine(to:CGPoint(x:0,y:y-k*0.75));arrow.addLine(to:CGPoint(x:k,y:y+k*0.5))
        if style == .provenance { arrow.close() }
        arrow.lineWidth=line*1.3;arrow.lineJoinStyle = .round;arrow.lineCapStyle = .round;arrow.stroke()
    }
}
