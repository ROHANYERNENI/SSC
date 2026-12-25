import Foundation
import AVFoundation

// Everything stays on this device. Recordings live in Documents,
// and a small JSON file remembers who said what, and when.
@MainActor
final class StoryStore: ObservableObject {
    @Published var stories: [Story] = []

    private var folder: URL {
        FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
    }

    private var indexFile: URL { folder.appendingPathComponent("stories.json") }

    func audioURL(for story: Story) -> URL? {
        guard let name = story.fileName else { return nil }
        return folder.appendingPathComponent(name)
    }

    func newRecordingURL() -> URL {
        folder.appendingPathComponent("story-\(UUID().uuidString).m4a")
    }

    func load() {
        guard let data = try? Data(contentsOf: indexFile),
              let saved = try? JSONDecoder().decode([Story].self, from: data) else {
            stories = Self.samples
            save()
            return
        }
        stories = saved
    }

    func add(_ story: Story) {
        stories.insert(story, at: 0)
        save()
    }

    func delete(_ story: Story) {
        if let url = audioURL(for: story) {
            try? FileManager.default.removeItem(at: url)
        }
        stories.removeAll { $0.id == story.id }
        save()
    }

    private func save() {
        if let data = try? JSONEncoder().encode(stories) {
            try? data.write(to: indexFile, options: .atomic)
        }
    }

    // Clearly marked samples, text only. No fake voices.
    static let samples: [Story] = [
        Story(
            person: "Sample: Ammamma",
            question: "Tell me about a power cut you still remember.",
            date: Date(),
            duration: 0,
            fileName: nil,
            isSample: true,
            note: "This is a sample card. Record your own family and this shelf becomes theirs."
        ),
        Story(
            person: "Sample: Tata",
            question: "What game did you play in the street as a kid?",
            date: Date(),
            duration: 0,
            fileName: nil,
            isSample: true,
            note: "Tap Record a story, pick a question, and hand them the phone."
        )
    ]
}

// Records one voice note at a time.
@MainActor
final class Recorder: ObservableObject {
    @Published var isRecording = false
    @Published var seconds: TimeInterval = 0
    @Published var permissionDenied = false

    private var recorder: AVAudioRecorder?
    private var timer: Timer?
    private(set) var currentURL: URL?

    func start(to url: URL) {
        AVAudioApplication.requestRecordPermission { [weak self] granted in
            Task { @MainActor in
                guard let self else { return }
                guard granted else {
                    self.permissionDenied = true
                    return
                }
                self.begin(url: url)
            }
        }
    }

    private func begin(url: URL) {
        do {
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(.playAndRecord, mode: .default, options: [.defaultToSpeaker])
            try session.setActive(true)

            let settings: [String: Any] = [
                AVFormatIDKey: Int(kAudioFormatMPEG4AAC),
                AVSampleRateKey: 44100,
                AVNumberOfChannelsKey: 1,
                AVEncoderAudioQualityKey: AVAudioQuality.high.rawValue
            ]
            recorder = try AVAudioRecorder(url: url, settings: settings)
            recorder?.record()
            currentURL = url
            seconds = 0
            isRecording = true

            timer = Timer.scheduledTimer(withTimeInterval: 0.25, repeats: true) { [weak self] _ in
                Task { @MainActor in
                    self?.seconds = self?.recorder?.currentTime ?? 0
                }
            }
        } catch {
            permissionDenied = true
        }
    }

    // Returns the finished file and its length, if there is one.
    func stop() -> (url: URL, duration: TimeInterval)? {
        timer?.invalidate()
        timer = nil
        let length = recorder?.currentTime ?? seconds
        recorder?.stop()
        recorder = nil
        isRecording = false
        guard let url = currentURL, length > 0.5 else { return nil }
        return (url, length)
    }

    func cancel() {
        _ = stop()
        if let url = currentURL {
            try? FileManager.default.removeItem(at: url)
        }
        currentURL = nil
    }
}

// Plays one story at a time.
@MainActor
final class Player: NSObject, ObservableObject, AVAudioPlayerDelegate {
    @Published var playingID: UUID?
    private var player: AVAudioPlayer?

    func toggle(story: Story, url: URL) {
        if playingID == story.id {
            player?.stop()
            playingID = nil
            return
        }
        do {
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(.playback, mode: .default)
            try session.setActive(true)
            player = try AVAudioPlayer(contentsOf: url)
            player?.delegate = self
            player?.play()
            playingID = story.id
        } catch {
            playingID = nil
        }
    }

    // Without this the button stays on "stop" after the story ends.
    nonisolated func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) {
        Task { @MainActor in
            self.playingID = nil
        }
    }
}

// The real flashlight. Simulator has none, and that is fine.
@MainActor
final class TorchLight: ObservableObject {
    @Published var isOn = false

    var isAvailable: Bool {
        AVCaptureDevice.default(for: .video)?.hasTorch ?? false
    }

    func toggle() {
        guard let device = AVCaptureDevice.default(for: .video), device.hasTorch else { return }
        do {
            try device.lockForConfiguration()
            // Always unlock, even if turning the torch on throws,
            // or the camera stays locked for the rest of the session.
            defer { device.unlockForConfiguration() }
            if device.torchMode == .on {
                device.torchMode = .off
                isOn = false
            } else {
                try device.setTorchModeOn(level: 0.7)
                isOn = true
            }
        } catch {
            isOn = false
        }
    }

    func turnOff() {
        if isOn { toggle() }
    }
}
