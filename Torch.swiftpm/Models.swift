import Foundation

// One saved voice. Sample cards have no audio file, just text,
// so the shelf does not look empty on first launch.
struct Story: Identifiable, Codable {
    var id = UUID()
    var person: String
    var question: String
    var date: Date
    var duration: TimeInterval
    var fileName: String?
    var isSample: Bool = false
    var note: String = ""

    var durationText: String {
        let total = Int(duration)
        return String(format: "%d:%02d", total / 60, total % 60)
    }

    var dateText: String {
        date.formatted(date: .abbreviated, time: .omitted)
    }
}

// The questions do the hard part. Nobody records "someday",
// but almost anyone will answer one good question.
enum Questions {
    static let all: [String] = [
        "What was your house like when you were ten?",
        "How did you meet the person you married?",
        "What food do you miss from your childhood?",
        "What was the first job you ever had?",
        "Tell me about a power cut you still remember.",
        "What game did you play in the street as a kid?",
        "What is one thing you never told anyone?",
        "What smell reminds you of home?",
        "Who taught you to cook, and what was the first dish?",
        "What did this town look like when you were young?",
        "What is the bravest thing you have ever done?",
        "What do you want us to remember about you?"
    ]

    static func random() -> String {
        all.randomElement() ?? all[0]
    }
}
