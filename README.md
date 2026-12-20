# Torch

Save their voices before the light goes out.

Grandparents' stories die with them. Nobody records them, because "someday"
never comes, until the voice is gone. Torch makes it one question and one
tap: the app asks, they talk, and their voice goes on a shelf that lives
only on your phone.

It is also a small ritual. Torch Mode turns on the real iPhone flashlight,
dims everything down, and gives you one good question to ask whoever is
sitting with you in the dark, the way families used to talk during a power
cut. If a good story starts, record it right there.

This is a prototype for the Swift Student Challenge. Placeholder name,
real idea.

## Features

- **Voice time capsule.** Guided question prompts, voice recording, and a
  shelf of story cards with who spoke, what they were asked, the date, and
  the length. Tap a card's play button to hear them again. Long-press a
  card to delete it.
- **Torch Mode.** The real flashlight, a calm dark screen, and swipeable
  question cards. Record an answer without leaving the dark.
- **Shadow puppets.** Simple hand-shape guides (dog, bird, rabbit, deer)
  to try against a wall with the torch on.
- **Private by design.** No account, no cloud, no tracking. Recordings and
  story cards stay in the app's Documents folder on the device.
- **Sample cards.** First launch shows two clearly marked text-only sample
  cards, so the shelf is not empty. No fake voices.

## Design

Built following Apple's Human Interface Guidelines: standard tab bar and
navigation, SF Symbols, Dynamic Type, VoiceOver labels, 44pt-plus touch
targets, and a dark appearance that suits the torch idea.

The interface uses **Liquid Glass** materials for cards, buttons, and the
torch controls, designed for **iOS 27.3** (Liquid Glass APIs arrived with
iOS 26). Availability checks fall back to frosted materials on older iOS,
so the prototype still runs on iOS 17 and later, but glass is the intended
look. Use a current Xcode so the Liquid Glass APIs are available.

## Run it in Xcode

You need a Mac with a current Xcode (one that supports Liquid Glass,
iOS 26 SDK or later; the app itself targets iOS 17+).

1. Clone the repo:

   ```sh
   git clone https://github.com/ROHANYERNENI/SSC.git
   cd SSC
   ```

2. Open the app playground package in Xcode:

   ```sh
   open Torch.swiftpm
   ```

   Or in Finder, double-click `Torch.swiftpm`. Xcode opens it like a
   normal project. This format was chosen over a plain `.xcodeproj` because
   it is the Swift Student Challenge submission format, it opens and runs
   the same way in Xcode, and there is no project file to break.

3. Pick a destination at the top of Xcode: your iPhone if it is plugged
   in or paired, or any iPhone simulator.

4. Press Run (Cmd+R).

5. First time you record, iOS asks for microphone permission. Allow it.
   The permission text is declared in `Torch.swiftpm/Package.swift`
   (the `microphone` capability), which is how app playgrounds declare
   `NSMicrophoneUsageDescription`.

6. Test the real torch on a real iPhone. The simulator has no flashlight,
   so Torch Mode shows a note there instead of crashing. Recording works
   in the simulator if your Mac has a microphone.

If Xcode asks about signing when running on your iPhone, select your
personal team under Signing & Capabilities. A free Apple ID team is enough
for running on your own device.

## Project structure

```text
Torch.swiftpm/
  Package.swift       App playground definition, mic permission, accent colour
  TorchApp.swift      App entry point
  ContentView.swift   Tab bar: Shelf, Torch, Shadows
  CapsuleView.swift   The shelf of story cards
  RecordView.swift    One question, one tap, they talk
  TorchModeView.swift Real flashlight plus question cards
  ShadowView.swift    Shadow-puppet guides
  Models.swift        Story model and the question list
  Store.swift         Storage, recorder, player, flashlight
  Theme.swift         Night colours and Liquid Glass helpers
```

## Honest prototype status

- Recording, playback, storage, flashlight, and all screens are real code,
  not mockups. There are no dead buttons.
- It has not been compiled yet. It was written carefully against
  conservative SwiftUI (iOS 17+) with Liquid Glass behind availability
  checks, but the first Xcode run is the true test. If something does not
  compile, it should be a small fix, not a redesign.
- No app icon asset yet. The playground uses a placeholder icon with the
  orange accent colour. A warm glow on near-black is the plan.
- Transcription, anniversary playback, and a family-tree shelf are roadmap,
  not in this prototype.

## Roadmap

- On-device transcription with the Speech framework, so stories are
  searchable and readable
- "Play one tonight" shuffle
- Anniversary playback ("One year ago today, Ammamma told this story")
- A real app icon and a final name
- Essay and three-minute demo for the Swift Student Challenge
