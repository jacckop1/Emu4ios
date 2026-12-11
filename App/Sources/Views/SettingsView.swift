import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var themes: ThemeStore
    @EnvironmentObject var gestures: GestureSettings
    @AppStorage("autoResume") private var autoResume = true
    @AppStorage("autoCoverArt") private var autoCoverArt = true
    @AppStorage("rewindEnabled") private var rewindEnabled = true
    @AppStorage("respectSilentSwitch") private var respectSilentSwitch = true
    @AppStorage("clipsEnabled") private var clipsEnabled = true
    @AppStorage("clipLength") private var clipLength = 30.0
    @AppStorage("cloudSyncEnabled") private var cloudSyncEnabled = true
    @State private var cloudAvailable = CloudSync.shared.isAvailable
    @AppStorage("tvMode") private var tvMode = true

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    NavigationLink { SavesView() } label: { Label("Saves & Backups", systemImage: "externaldrive") }
                    Toggle("Find Cover Art Automatically", isOn: $autoCoverArt)
                } header: {
                    Text("Library")
                } footer: {
                    Text("Identifies your games and downloads their box art and official names from the free libretro game database. Needs an internet connection the first time.")
                }

                Section("Playing") {
                    Toggle("Resume Where You Left Off", isOn: $autoResume)
                    Toggle("Rewind", isOn: $rewindEnabled)
                    Toggle("Mute With Silent Switch", isOn: $respectSilentSwitch)
                    Toggle("Play on TV When Connected", isOn: $tvMode)
                }

                Section {
                    ForEach(ScreenGesture.allCases) { gesture in
                        Picker(gesture.displayName, selection: Binding(
                            get: { gestures.action(for: gesture) },
                            set: { gestures.mapping[gesture] = $0 })) {
                            ForEach(GestureAction.allCases) { Text($0.displayName).tag($0) }
                        }
                    }
                    Button("Reset Gestures") { gestures.mapping = GestureSettings.defaults }
                } header: {
                    Text("Screen Gestures")
                } footer: {
                    Text("Gestures work on the game screen while you play.")
                }

                Section {
                    Toggle("Gameplay Clips", isOn: $clipsEnabled)
                    if clipsEnabled {
                        Picker("Clip Length", selection: $clipLength) {
                            Text("15 seconds").tag(15.0)
                            Text("30 seconds").tag(30.0)
                            Text("60 seconds").tag(60.0)
                        }
                    }
                } header: {
                    Text("Clips")
                } footer: {
                    Text("Records the game screen and sound in the background so you can save the last moments to Photos from the menu, a gesture, or a Clip button on your controller.")
                }

                Section {
                    Toggle("iCloud Sync", isOn: $cloudSyncEnabled)
                    if cloudSyncEnabled {
                        if cloudAvailable {
                            Button("Sync Now") { CloudSync.shared.syncNow() }
                        } else {
                            Text("iCloud isn't available. Make sure you're signed in to iCloud and iCloud Drive is on.")
                                .font(.footnote).foregroundStyle(.secondary)
                        }
                    }
                } header: {
                    Text("Sync")
                } footer: {
                    Text("Syncs saves, save states and themes between your devices.")
                }

                Section {
                    AppIconPicker()
                    NavigationLink {
                        IconStudioView()
                    } label: {
                        Label("Design Your Own Icon", systemImage: "paintpalette")
                    }
                } header: {
                    Text("App Icon")
                }

                Section {
                    NavigationLink { AchievementSettingsView() } label: {
                        Label("RetroAchievements", systemImage: "trophy")
                    }
                } header: {
                    Text("Achievements")
                } footer: {
                    Text("Earn achievements in thousands of classic games with a free RetroAchievements account.")
                }

                Section {
                    NavigationLink { ConsoleSettingsView() } label: {
                        Label("Consoles & BIOS", systemImage: "gamecontroller")
                    }
                } header: {
                    Text("Consoles")
                } footer: {
                    Text("\(GameSystem.available.count) consoles. Tune resolution and other options, and check BIOS files.")
                }

                Section("Developed by") {
                    Text("Kira Plus").font(.headline)
                    Link(destination: URL(string: "https://t.me/ikiraplus")!) {
                        Label("Telegram Channel", systemImage: "paperplane.fill")
                    }
                    Link(destination: URL(string: "https://t.me/ikira18")!) {
                        Label("Support-Buy Cert", systemImage: "headphones")
                    }
                    Link(destination: URL(string: "https://ipastore.pages.dev")!) {
                        Label("ipaStore", systemImage: "globe")
                    }
                }
                Section {
                    NavigationLink("Open Source Notices") { LegalView() }
                }

            }
            .navigationTitle(themes.active.label(.settingsTitle))
            .onAppear { cloudAvailable = CloudSync.shared.isAvailable }
        }
    }
}

struct AppIconPicker: View {
    @State private var current = UIApplication.shared.alternateIconName

    private struct IconOption: Identifiable {
        let name: String?
        let title: String
        let preview: String
        var id: String { title }
    }

    private let icons: [IconOption] = [
        IconOption(name: nil, title: "Classic", preview: "IconPreview-Default"),
        IconOption(name: "AppIcon-Neon", title: "Neon", preview: "IconPreview-Neon"),
        IconOption(name: "AppIcon-Retro", title: "Pea Soup", preview: "IconPreview-Retro"),
        IconOption(name: "AppIcon-Candy", title: "Candy", preview: "IconPreview-Candy"),
        IconOption(name: "AppIcon-Midnight", title: "Midnight", preview: "IconPreview-Midnight"),
        IconOption(name: "AppIcon-Gold", title: "Gold", preview: "IconPreview-Gold"),
        IconOption(name: "AppIcon-Ocean", title: "Ocean", preview: "IconPreview-Ocean"),
        IconOption(name: "AppIcon-Lava", title: "Lava", preview: "IconPreview-Lava"),
        IconOption(name: "AppIcon-Mint", title: "Mint", preview: "IconPreview-Mint"),
        IconOption(name: "AppIcon-BigFour", title: "Big 4", preview: "IconPreview-BigFour"),
    ]

    var body: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 14) {
                ForEach(icons) { icon in
                    Button {
                        UIApplication.shared.setAlternateIconName(icon.name) { error in
                            if error == nil { current = icon.name }
                        }
                    } label: {
                        VStack(spacing: 6) {
                            Image(icon.preview)
                                .resizable()
                                .frame(width: 60, height: 60)
                                .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
                                .overlay(RoundedRectangle(cornerRadius: 14, style: .continuous)
                                    .strokeBorder(current == icon.name ? Color.accentColor : .clear, lineWidth: 3))
                            Text(icon.title).font(.caption)
                        }
                    }
                    .buttonStyle(.plain)
                }
            }
            .padding(.vertical, 4)
        }
    }
}

struct LegalView: View {
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text("Kira PSX Lite").font(.title2.bold())
                Text("Customized by Kira Plus. Based on Emu4ios by fuxkingjosh and contributors, licensed under the GNU General Public License v3.")
                Text("PlayStation emulation: PCSX-ReARMed by its contributors, GPL-2.0-or-later. RetroAchievements client: rcheevos and contributors, MIT.")
                Text("Original copyright and license notices are retained in the app and corresponding source distribution. The complete corresponding source and license information are provided with the release.")
                Text("Not affiliated with Sony or the emulator projects. All trademarks belong to their respective owners. Only use game content you have permission to use.")
                if let url = Bundle.main.url(forResource: "OpenSourceLicense", withExtension: "txt"),
                   let license = try? String(contentsOf: url, encoding: .utf8) {
                    Divider()
                    Text(license).font(.caption).textSelection(.enabled)
                }
            }
            .padding()
        }
        .navigationTitle("Open Source Notices")
    }
}
