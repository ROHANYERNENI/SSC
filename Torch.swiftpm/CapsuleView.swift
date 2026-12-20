import SwiftUI

// The shelf of voices.
struct CapsuleView: View {
    @EnvironmentObject var store: StoryStore
    @StateObject private var player = Player()
    @State private var showingRecorder = false

    var body: some View {
        NavigationStack {
            ZStack {
                NightBackground()

                ScrollView {
                    VStack(alignment: .leading, spacing: 18) {
                        header

                        Button {
                            showingRecorder = true
                        } label: {
                            Label("Record a story", systemImage: "mic.fill")
                                .font(.headline)
                                .foregroundStyle(.black)
                                .frame(maxWidth: .infinity, minHeight: 54)
                        }
                        .buttonStyle(.plain)
                        .glassGlow()
                        .accessibilityHint("Ask someone a question and save their voice")

                        ForEach(store.stories) { story in
                            StoryCard(story: story, player: player)
                                .contextMenu {
                                    Button(role: .destructive) {
                                        store.delete(story)
                                    } label: {
                                        Label("Delete story", systemImage: "trash")
                                    }
                                }
                        }

                        Text("Everything stays on this phone. No account, no cloud.")
                            .font(.footnote)
                            .foregroundStyle(Theme.cream.opacity(0.65))
                            .frame(maxWidth: .infinity)
                            .padding(.top, 6)
                    }
                    .padding(20)
                }
            }
            .navigationTitle("Torch")
            .toolbarColorScheme(.dark, for: .navigationBar)
            .sheet(isPresented: $showingRecorder) {
                RecordView(question: Questions.random())
            }
        }
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("When did you last hear\nyour grandmother's story?")
                .font(.title2.weight(.semibold))
                .foregroundStyle(Theme.cream)

            Text("Save their voices before the light goes out.")
                .font(.subheadline)
                .foregroundStyle(Theme.cream.opacity(0.75))
        }
        .accessibilityElement(children: .combine)
    }
}

struct StoryCard: View {
    @EnvironmentObject var store: StoryStore
    let story: Story
    @ObservedObject var player: Player

    var body: some View {
        HStack(alignment: .top, spacing: 14) {
            playButton

            VStack(alignment: .leading, spacing: 5) {
                HStack(spacing: 8) {
                    Text(story.person)
                        .font(.headline)
                        .foregroundStyle(Theme.cream)

                    if story.isSample {
                        Text("SAMPLE")
                            .font(.caption2.weight(.bold))
                            .foregroundStyle(Theme.glow)
                    }
                }

                Text(story.question)
                    .font(.subheadline)
                    .foregroundStyle(Theme.cream.opacity(0.85))

                if !story.note.isEmpty {
                    Text(story.note)
                        .font(.footnote)
                        .foregroundStyle(Theme.cream.opacity(0.65))
                }

                Text(story.isSample ? story.dateText : "\(story.dateText) - \(story.durationText)")
                    .font(.caption)
                    .foregroundStyle(Theme.cream.opacity(0.55))
            }

            Spacer(minLength: 0)
        }
        .padding(16)
        .glassCard()
    }

    @ViewBuilder
    private var playButton: some View {
        if let url = store.audioURL(for: story) {
            Button {
                player.toggle(story: story, url: url)
            } label: {
                Image(systemName: player.playingID == story.id ? "stop.circle.fill" : "play.circle.fill")
                    .font(.system(size: 38))
                    .foregroundStyle(Theme.glow)
                    .frame(width: 48, height: 48)
            }
            .buttonStyle(.plain)
            .accessibilityLabel(player.playingID == story.id ? "Stop \(story.person)" : "Play \(story.person)")
        } else {
            Image(systemName: "waveform")
                .font(.system(size: 24))
                .foregroundStyle(Theme.cream.opacity(0.5))
                .frame(width: 48, height: 48)
                .accessibilityHidden(true)
        }
    }
}
