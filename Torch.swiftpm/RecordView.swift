import SwiftUI

// One question, one tap, they talk.
struct RecordView: View {
    @EnvironmentObject var store: StoryStore
    @Environment(\.dismiss) private var dismiss
    @StateObject private var recorder = Recorder()

    @State var question: String
    @State private var person = ""
    @State private var finished: (url: URL, duration: TimeInterval)?
    @State private var saved = false

    var body: some View {
        ZStack {
            NightBackground()

            VStack(spacing: 22) {
                Capsule()
                    .fill(Theme.cream.opacity(0.35))
                    .frame(width: 44, height: 5)
                    .padding(.top, 10)
                    .accessibilityHidden(true)

                Text("Ask them this")
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(Theme.glow)

                Text(question)
                    .font(.title3.weight(.semibold))
                    .multilineTextAlignment(.center)
                    .foregroundStyle(Theme.cream)
                    .padding(.horizontal)

                Button("Another question") {
                    question = Questions.random()
                }
                .font(.subheadline)
                .foregroundStyle(Theme.cream.opacity(0.8))
                .frame(minHeight: 44)

                TextField("Who is speaking? e.g. Ammamma", text: $person)
                    .textFieldStyle(.plain)
                    .foregroundStyle(Theme.cream)
                    .padding(14)
                    .glassCard(cornerRadius: 16)
                    .accessibilityLabel("Who is speaking")

                Spacer()

                if recorder.permissionDenied {
                    Text("Microphone is off for Torch. Turn it on in Settings, then come back.")
                        .font(.footnote)
                        .multilineTextAlignment(.center)
                        .foregroundStyle(Theme.cream.opacity(0.8))
                }

                recordButton

                Text(statusText)
                    .font(.footnote)
                    .foregroundStyle(Theme.cream.opacity(0.7))

                if finished != nil {
                    Button {
                        save()
                    } label: {
                        Label("Save to the shelf", systemImage: "checkmark")
                            .font(.headline)
                            .foregroundStyle(.black)
                            .frame(maxWidth: .infinity, minHeight: 54)
                    }
                    .buttonStyle(.plain)
                    .glassGlow()
                }

                Button("Cancel", role: .cancel) {
                    recorder.cancel()
                    dismiss()
                }
                .foregroundStyle(Theme.cream.opacity(0.8))
                .frame(minHeight: 44)
            }
            .padding(20)
        }
        .presentationDetents([.large])
        .onDisappear {
            // Swiping the sheet away should not leave a recording
            // running or a half-finished file behind.
            if !saved {
                recorder.cancel()
            }
        }
    }

    private var recordButton: some View {
        Button {
            if recorder.isRecording {
                finished = recorder.stop()
            } else {
                if let finished {
                    try? FileManager.default.removeItem(at: finished.url)
                }
                finished = nil
                recorder.start(to: store.newRecordingURL())
            }
        } label: {
            ZStack {
                Circle()
                    .fill(recorder.isRecording ? Color.red : Theme.glow)
                    .frame(width: 84, height: 84)
                Image(systemName: recorder.isRecording ? "stop.fill" : "mic.fill")
                    .font(.system(size: 30, weight: .semibold))
                    .foregroundStyle(.white)
            }
        }
        .buttonStyle(.plain)
        .accessibilityLabel(recorder.isRecording ? "Stop recording" : "Start recording")
    }

    private var statusText: String {
        if recorder.isRecording {
            let total = Int(recorder.seconds)
            return String(format: "Recording %d:%02d", total / 60, total % 60)
        }
        if let finished {
            let total = Int(finished.duration)
            return String(format: "Got it. %d:%02d of their voice.", total / 60, total % 60)
        }
        return "Hand them the phone. Just listen."
    }

    private func save() {
        guard let finished else { return }
        let name = person.trimmingCharacters(in: .whitespaces)
        store.add(Story(
            person: name.isEmpty ? "Family" : name,
            question: question,
            date: Date(),
            duration: finished.duration,
            fileName: finished.url.lastPathComponent
        ))
        saved = true
        dismiss()
    }
}
