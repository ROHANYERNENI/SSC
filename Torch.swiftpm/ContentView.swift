import SwiftUI

struct ContentView: View {
    var body: some View {
        TabView {
            CapsuleView()
                .tabItem {
                    Label("Shelf", systemImage: "waveform")
                }

            TorchModeView()
                .tabItem {
                    Label("Torch", systemImage: "flashlight.on.fill")
                }

            ShadowView()
                .tabItem {
                    Label("Shadows", systemImage: "hand.raised.fill")
                }
        }
    }
}
