import SwiftUI

// Point the torch at a wall and try these with your hands.
struct ShadowView: View {
    @State private var selected = 0

    private let guides: [(name: String, symbol: String, steps: String)] = [
        ("Dog", "dog.fill", "One hand flat for the head, thumb up for the ear. Move your little finger and the dog barks."),
        ("Bird", "bird.fill", "Cross your wrists, thumbs touching. Flap your fingers slowly and the bird flies."),
        ("Rabbit", "hare.fill", "Fist with two fingers up for ears. Wiggle them and the rabbit listens."),
        ("Deer", "leaf.fill", "Both hands up, fingers spread like antlers. Tilt your head and the deer looks around.")
    ]

    var body: some View {
        NavigationStack {
            ZStack {
                NightBackground()

                ScrollView {
                    VStack(spacing: 20) {
                        Text("Shadow puppets")
                            .font(.title2.weight(.semibold))
                            .foregroundStyle(Theme.cream)

                        Text("Turn on Torch Mode, point the light at a wall, and hold your hands in between.")
                            .font(.subheadline)
                            .multilineTextAlignment(.center)
                            .foregroundStyle(Theme.cream.opacity(0.75))

                        // The wall.
                        ZStack {
                            RoundedRectangle(cornerRadius: 28, style: .continuous)
                                .fill(Theme.cream.opacity(0.92))

                            Image(systemName: guides[selected].symbol)
                                .font(.system(size: 130))
                                .foregroundStyle(.black.opacity(0.82))
                                .accessibilityLabel("\(guides[selected].name) shadow")
                        }
                        .frame(height: 280)
                        .shadow(color: Theme.glow.opacity(0.35), radius: 30)

                        Text(guides[selected].steps)
                            .font(.body)
                            .multilineTextAlignment(.center)
                            .foregroundStyle(Theme.cream)
                            .padding(18)
                            .frame(maxWidth: .infinity)
                            .glassCard()

                        HStack(spacing: 12) {
                            ForEach(Array(guides.enumerated()), id: \.offset) { index, guide in
                                Button(guide.name) {
                                    selected = index
                                }
                                .font(.subheadline.weight(.semibold))
                                .foregroundStyle(selected == index ? .black : Theme.cream)
                                .frame(maxWidth: .infinity, minHeight: 48)
                                .modifier(GuideButtonGlass(isSelected: selected == index))
                                .accessibilityLabel("\(guide.name) shadow guide")
                            }
                        }
                        .buttonStyle(.plain)
                    }
                    .padding(20)
                }
            }
            .navigationTitle("Shadows")
            .toolbarColorScheme(.dark, for: .navigationBar)
        }
    }
}

private struct GuideButtonGlass: ViewModifier {
    let isSelected: Bool

    func body(content: Content) -> some View {
        if isSelected {
            content.glassGlow(cornerRadius: 16)
        } else {
            content.glassCard(cornerRadius: 16)
        }
    }
}
