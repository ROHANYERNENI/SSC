import SwiftUI

// Calm night colours with one warm accent, like torchlight.
enum Theme {
    static let night = Color(red: 0.05, green: 0.04, blue: 0.08)
    static let nightSoft = Color(red: 0.12, green: 0.09, blue: 0.16)
    static let glow = Color(red: 1.0, green: 0.62, blue: 0.25)
    static let cream = Color(red: 1.0, green: 0.95, blue: 0.88)
}

struct NightBackground: View {
    var body: some View {
        LinearGradient(
            colors: [Theme.nightSoft, Theme.night],
            startPoint: .top,
            endPoint: .bottom
        )
        .ignoresSafeArea()
    }
}

extension View {
    // Liquid Glass on iOS 26 and later, a frosted material before that.
    // The design is made for glass; the fallback just keeps it running.
    @ViewBuilder
    func glassCard(cornerRadius: CGFloat = 24) -> some View {
        if #available(iOS 26.0, *) {
            self.glassEffect(.regular, in: .rect(cornerRadius: cornerRadius))
        } else {
            self.background(
                .ultraThinMaterial,
                in: RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
            )
        }
    }

    // Warm glass for the main action on a screen.
    @ViewBuilder
    func glassGlow(cornerRadius: CGFloat = 24) -> some View {
        if #available(iOS 26.0, *) {
            self.glassEffect(
                .regular.tint(Theme.glow.opacity(0.55)),
                in: .rect(cornerRadius: cornerRadius)
            )
        } else {
            self.background(
                Theme.glow.opacity(0.85),
                in: RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
            )
        }
    }
}
