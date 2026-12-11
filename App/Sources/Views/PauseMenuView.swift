import SwiftUI

struct PauseMenuView: View {
    @ObservedObject var session: EmulatorSession
    let theme: Theme
    @Binding var controllerHidden: Bool
    @Binding var overlayOpacity: Double
    @Binding var overlayStyle: PSXOverlayStyle
    let onEditLayout: () -> Void
    let onQuit: (Bool) -> Void

    @EnvironmentObject var themes: ThemeStore
    @EnvironmentObject var library: GameLibrary
    @State private var confirmRestart = false
    @State private var showExitSlots = false
    @State private var overwriteSlot: Int?
    @State private var savingAndExiting = false
    @State private var saveFailure = false

    private var style: AppStyle { theme.style }
    private static let previewSkin = ControllerSkin.standard(for: .ps1)

    var body: some View {
        NavigationStack {
            List {
                Section {
                    Button { session.closeMenu() } label: {
                        Label(theme.label(.resume), systemImage: "play.fill").font(style.font(.headline, weight: .bold))
                    }
                }

                Section(theme.label(.saveState)) {
                    SaveSlotsGrid(session: session, mode: .save)
                }

                Section(theme.label(.loadState)) {
                    if session.saveStates.isEmpty {
                        Text("No save states yet").foregroundStyle(.secondary)
                    } else {
                        SaveSlotsGrid(session: session, mode: .load)
                    }
                }

                Section(theme.label(.speed)) {
                    Picker(theme.label(.speed), selection: Binding(
                        get: { session.isFastForwarding ? session.speedPreset : 1 },
                        set: { session.setSpeed($0) })) {
                        ForEach([0.5, 1, 1.5, 2, 3, 4, 8], id: \.self) { value in
                            Text("\(value.formatted())×").tag(value)
                        }
                    }
                    .pickerStyle(.segmented)
                }

                Section("Controller Opacity") {
                    HStack {
                        Image(systemName: "circle.lefthalf.filled").foregroundStyle(.secondary)
                        Slider(value: $overlayOpacity, in: 0.1...1.0, step: 0.05)
                            .accessibilityLabel("Controller opacity")
                            .accessibilityValue("\(Int((overlayOpacity * 100).rounded())) percent")
                        Text("\(Int((overlayOpacity * 100).rounded()))%")
                            .monospacedDigit()
                            .frame(minWidth: 48, alignment: .trailing)
                    }
                    Button("Reset to 50%") { overlayOpacity = 0.5 }
                        .font(.subheadline)
                }

                Section("Controller Style") {
                    Picker("Button Style", selection: $overlayStyle) {
                        ForEach(PSXOverlayStyle.allCases) { option in
                            Text(option.title).tag(option)
                        }
                    }
                    .pickerStyle(.menu)
                    VStack(alignment: .leading, spacing: 8) {
                        ZStack {
                            LinearGradient(colors: [Color(red: 0.18, green: 0.34, blue: 0.46), Color(red: 0.12, green: 0.15, blue: 0.20)], startPoint: .topLeading, endPoint: .bottomTrailing)
                            ControllerOverlay(layout: Self.previewSkin.landscape, skin: Self.previewSkin,
                                              actions: ControllerActions(), overlayStyle: overlayStyle,
                                              overlayOpacity: overlayOpacity)
                                .allowsHitTesting(false)
                                .accessibilityHidden(true)
                        }
                        .aspectRatio(2.17, contentMode: .fit)
                        .frame(maxWidth: 440)
                        .clipShape(RoundedRectangle(cornerRadius: 12))
                        .frame(maxWidth: .infinity)
                        Text(overlayStyle.description).font(.caption).foregroundStyle(.secondary)
                    }
                    .padding(.vertical, 4)
                }

                Section(theme.label(.screenFilter)) {
                    Picker(theme.label(.screenFilter), selection: Binding(
                        get: { theme.screen.filter },
                        set: { newValue in
                            var editable = themes.editableTheme(theme, library: library)
                            editable.screen.filter = newValue
                            themes.save(editable)
                        })) {
                        ForEach(ScreenFilter.allCases) { Text($0.displayName).tag($0) }
                    }
                    Picker("Frame", selection: Binding(
                        get: { theme.screen.bezel },
                        set: { newValue in
                            var editable = themes.editableTheme(theme, library: library)
                            editable.screen.bezel = newValue
                            themes.save(editable)
                        })) {
                        ForEach(BezelStyle.allCases) { Text($0.displayName).tag($0) }
                    }
                }

                Section {
                    NavigationLink {
                        AchievementListView()
                    } label: {
                        Label("Achievements", systemImage: "trophy")
                    }
                    NavigationLink {
                        InvitePlayersView(system: session.game.system)
                    } label: {
                        Label("Invite Players", systemImage: "person.2.wave.2")
                    }
                    NavigationLink {
                        CheatsEditor(gameID: session.game.id, session: session)
                    } label: {
                        Label(theme.label(.cheats), systemImage: "wand.and.stars")
                    }
                    Button {
                        session.isMenuOpen = false
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.45) { onEditLayout() }
                    } label: {
                        Label(theme.label(.editController), systemImage: "slider.horizontal.below.rectangle")
                    }
                    Toggle(isOn: $controllerHidden) {
                        Label("Hide Touch Controls", systemImage: "eye.slash")
                    }
                    Button { session.takeScreenshot() } label: { Label("Screenshot", systemImage: "camera") }
                    Button { session.saveClip() } label: { Label("Save Last \(Int(ClipRecorder.shared.clipLength))s Clip", systemImage: "film") }
                }

                Section {
                    Button { confirmRestart = true } label: { Label(theme.label(.restart), systemImage: "arrow.counterclockwise") }

                }
            }
            .navigationTitle(session.game.title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItemGroup(placement: .topBarTrailing) {
                    Button("Exit") { onQuit(false) }
                        .foregroundStyle(.red)
                        .disabled(savingAndExiting)
                    Button("Exit & Save") { showExitSlots = true }
                        .fontWeight(.semibold)
                        .disabled(savingAndExiting)
                }
            }
            .confirmationDialog("Save and exit — choose a slot", isPresented: $showExitSlots, titleVisibility: .visible) {
                ForEach(1...9, id: \.self) { slot in
                    let occupied = session.saveStates.contains { $0.slot == slot }
                    Button("Slot \(slot) — \(occupied ? "Saved" : "Empty")") {
                        if occupied { overwriteSlot = slot } else { saveAndExit(slot) }
                    }
                }
                Button("Cancel", role: .cancel) {}
            }
            .alert("Overwrite saved slot?", isPresented: Binding(
                get: { overwriteSlot != nil },
                set: { if !$0 { overwriteSlot = nil } })) {
                Button("Overwrite", role: .destructive) {
                    if let slot = overwriteSlot { saveAndExit(slot) }
                    overwriteSlot = nil
                }
                Button("Cancel", role: .cancel) { overwriteSlot = nil }
            }
            .alert("Save failed", isPresented: $saveFailure) {
                Button("OK", role: .cancel) {}
            } message: {
                Text("Your game is still open. Try saving again.")
            }
            .interactiveDismissDisabled(savingAndExiting)
            .confirmationDialog("Restart the game? Unsaved progress will be lost.", isPresented: $confirmRestart, titleVisibility: .visible) {
                Button(theme.label(.restart), role: .destructive) { session.restart() }
            }
            .overlay(alignment: .bottom) {
                // Messages (clip saved, screenshot, etc.) need to show here too, since the menu covers the game.
                if let toast = session.toast {
                    Text(toast)
                        .font(style.font(.subheadline, weight: .semibold))
                        .padding(.horizontal, 16).padding(.vertical, 10)
                        .background(.regularMaterial, in: Capsule())
                        .padding(.bottom, 24)
                        .transition(.move(edge: .bottom).combined(with: .opacity))
                }
            }
            .animation(.spring(duration: 0.3), value: session.toast)
        }
        .tint(style.accent.color)
    }

    private func saveAndExit(_ slot: Int) {
        guard !savingAndExiting else { return }
        savingAndExiting = true
        guard session.writeState(slot: slot, announce: false) else {
            savingAndExiting = false
            saveFailure = true
            return
        }
        session.showToast("Done")
        Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(850))
            // The selected slot is already written; do not overwrite it or create an extra auto-state.
            onQuit(false)
        }
    }
}

struct SaveSlotsGrid: View {
    enum Mode { case save, load }
    @ObservedObject var session: EmulatorSession
    let mode: Mode

    var body: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 12) {
                ForEach(slots, id: \.self) { slot in
                    let info = session.saveStates.first { $0.slot == slot }
                    Button {
                        switch mode {
                        case .save:
                            session.writeState(slot: slot)
                        case .load:
                            if let info, session.loadState(info) { session.closeMenu() }
                        }
                    } label: {
                        VStack(spacing: 6) {
                            ZStack {
                                RoundedRectangle(cornerRadius: 8).fill(Color.secondary.opacity(0.15))
                                if let info, let image = UIImage(contentsOfFile: info.screenshotURL.path) {
                                    Image(uiImage: image).resizable().interpolation(.none).scaledToFit()
                                        .clipShape(RoundedRectangle(cornerRadius: 8))
                                } else {
                                    Image(systemName: mode == .save ? "plus" : "tray").foregroundStyle(.secondary)
                                }
                            }
                            .frame(width: 120, height: 80)
                            Text(title(slot)).font(.caption.bold())
                            Text(info?.date.formatted(date: .abbreviated, time: .shortened) ?? "Empty")
                                .font(.caption2).foregroundStyle(.secondary)
                        }
                    }
                    .buttonStyle(.plain)
                    .disabled(mode == .load && info == nil)
                    .contextMenu {
                        if let info {
                            Button("Delete", role: .destructive) { session.deleteState(info) }
                        }
                    }
                }
            }
            .padding(.vertical, 4)
        }
    }

    private var slots: [Int] {
        switch mode {
        case .save: return Array(1...9)
        case .load:
            let used = Set(session.saveStates.map(\.slot))
            return [EmulatorSession.autoSlot, EmulatorSession.quickSlot].filter(used.contains) + (1...9).filter(used.contains)
        }
    }

    private func title(_ slot: Int) -> String {
        switch slot {
        case EmulatorSession.autoSlot: return "Auto Save"
        case EmulatorSession.quickSlot: return "Quick Save"
        default: return "Slot \(slot)"
        }
    }
}

struct CheatsEditor: View {
    let gameID: String
    let session: EmulatorSession?
    @EnvironmentObject var library: GameLibrary
    @State private var name = ""
    @State private var code = ""
    @State private var error: String?

    private var game: Game? { library.game(id: gameID) }

    var body: some View {
        Form {
            if let game {
                Section {
                    NavigationLink {
                        CheatLibraryView(game: game) { name, code in
                            mutate { $0.cheats.append(Cheat(name: name, code: code, enabled: false)) }
                            PlayStats.shared.log(.cheatAdded)
                        }
                    } label: {
                        Label("Browse Cheat Library", systemImage: "books.vertical")
                    }
                } footer: {
                    Text("Cheats added from the library start switched off — turn on the ones you want below.")
                }
            }
            Section {
                TextField("Name (e.g. Infinite Health)", text: $name)
                TextField("Code", text: $code, axis: .vertical)
                    .font(.system(.body, design: .monospaced))
                    .textInputAutocapitalization(.characters)
                    .autocorrectionDisabled()
                    .lineLimit(2...6)
                if let error { Text(error).foregroundStyle(.red).font(.footnote) }
                Button("Add Cheat") { add() }.disabled(code.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            } header: {
                Text("New Cheat")
            } footer: {
                Text("Supports GameShark, Action Replay, CodeBreaker and Game Genie codes. Put each line of a multi-line code on its own line.")
            }

            if let game, !game.cheats.isEmpty {
                Section("Cheats") {
                    ForEach(game.cheats) { cheat in
                        Toggle(isOn: Binding(
                            get: { cheat.enabled },
                            set: { on in mutate { g in
                                if let i = g.cheats.firstIndex(where: { $0.id == cheat.id }) { g.cheats[i].enabled = on }
                            } })) {
                            VStack(alignment: .leading) {
                                Text(cheat.name)
                                Text(cheat.code).font(.caption.monospaced()).foregroundStyle(.secondary).lineLimit(1)
                            }
                        }
                    }
                    .onDelete { offsets in mutate { $0.cheats.remove(atOffsets: offsets) } }
                }
            }
        }
        .navigationTitle("Cheats")
    }

    private func add() {
        let trimmed = code.trimmingCharacters(in: .whitespacesAndNewlines)
        if let session, !session.validateCheat(trimmed) {
            error = "That code wasn't recognized for this game."
            session.applyCheats(game?.cheats ?? [])
            return
        }
        error = nil
        let label = name.isEmpty ? "Cheat \((game?.cheats.count ?? 0) + 1)" : name
        mutate { $0.cheats.append(Cheat(name: label, code: trimmed)) }
        PlayStats.shared.log(.cheatAdded)
        name = ""
        code = ""
    }

    private func mutate(_ change: (inout Game) -> Void) {
        guard var g = game else { return }
        change(&g)
        library.update(g)
        session?.applyCheats(g.cheats)
    }
}
