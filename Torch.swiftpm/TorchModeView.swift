import SwiftUI

// Lights out. Real flashlight, real people, one good question.
struct TorchModeView: View {
    @StateObject private var torch = TorchLight()
    @State private var page = 0
    @State private var showingRecorder = false

    var body: some View {
        NavigationStack {
            ZStack {
                NightBackground()

                // A soft pool of light behind everything.
                Circle()
                    .fill(Theme.glow.opacity(torch.isOn ? 0.35 : 0.14))
                    .frame(width: 340, height: 340)
                    .blur(radius: 70)
                    .animation(.easeInOut(duration: 0.6), value: torch.isOn)
                    .accessibilityHidden(true)

                VStack(spacing: 20) {
                    Text("Sit together.\nAsk one question.")
                        .font(.title2.weight(.semibold))
                        .multilineTextAlignment(.center)
                        .foregroundStyle(Theme.cream)

                    TabView(selection: $page) {
                        ForEach(Array(Questions.all.enumerated()), id: \.offset) { index, question in
                            Text(question)
                                .font(.title3.weight(.medium))
                                .multilineTextAlignment(.center)
                                .foregroundStyle(Theme.cream)
                                .padding(24)
                                .frame(maxWidth: .infinity, minHeight: 170)
                                .glassCard()
                                .padding(.horizontal, 20)
                                .tag(index)
                        }
                    }
                    .tabViewStyle(.page(indexDisplayMode: .never))
                    .frame(height: 210)
                    .accessibilityLabel("Question cards. Swipe for another question.")

                    Text("Swipe for another question")
                        .font(.caption)
                        .foregroundStyle(Theme.cream.opacity(0.6))

                    Spacer()

                    torchButton

                    if !torch.isAvailable {
                        Text("No flashlight here. On a real iPhone, this button lights the room.")
                            .font(.footnote)
                            .multilineTextAlignment(.center)
                            .foregroundStyle(Theme.cream.opacity(0.7))
                            .padding(.horizontal)
                    }

                    Button {
                        showingRecorder = true
                    } label: {
                        Label("Record this answer", systemImage: "mic.fill")
                            .font(.headline)
                            .foregroundStyle(Theme.cream)
                            .frame(maxWidth: .infinity, minHeight: 54)
                    }
                    .buttonStyle(.plain)
                    .glassCard()
                }
                .padding(20)
            }
            .navigationTitle("Torch Mode")
            .toolbarColorScheme(.dark, for: .navigationBar)
            .sheet(isPresented: $showingRecorder) {
                RecordView(question: Questions.all[page])
            }
            .onDisappear {
                torch.turnOff()
            }
        }
    }

    private var torchButton: some View {
        Button {
            torch.toggle()
        } label: {
            VStack(spacing: 8) {
                Image(systemName: torch.isOn ? "flashlight.on.fill" : "flashlight.off.fill")
                    .font(.system(size: 34))
                Text(torch.isOn ? "Torch on" : "Turn on the torch")
                    .font(.headline)
            }
            .foregroundStyle(torch.isOn ? .black : Theme.cream)
            .frame(width: 190, height: 110)
        }
        .buttonStyle(.plain)
        .modifier(TorchButtonGlass(isOn: torch.isOn))
        .accessibilityLabel(torch.isOn ? "Turn torch off" : "Turn torch on")
        .accessibilityHint("Uses the real iPhone flashlight")
    }
}

// Glowing glass when lit, plain glass when dark.
private struct TorchButtonGlass: ViewModifier {
    let isOn: Bool

    func body(content: Content) -> some View {
        if isOn {
            content.glassGlow(cornerRadius: 28)
        } else {
            content.glassCard(cornerRadius: 28)
        }
    }
}
