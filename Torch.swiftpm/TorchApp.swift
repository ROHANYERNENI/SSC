import SwiftUI

@main
struct TorchApp: App {
    @StateObject private var store = StoryStore()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(store)
                .preferredColorScheme(.dark)
                .tint(Theme.glow)
                .onAppear {
                    store.load()
                }
        }
    }
}
