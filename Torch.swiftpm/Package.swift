// swift-tools-version: 5.9

import PackageDescription
import AppleProductTypes

let package = Package(
    name: "Torch",
    platforms: [
        .iOS("17.0")
    ],
    products: [
        .iOSApplication(
            name: "Torch",
            targets: ["AppModule"],
            bundleIdentifier: "com.rohan.torch",
            displayVersion: "1.0",
            bundleVersion: "1",
            accentColor: .presetColor(.orange),
            supportedDeviceFamilies: [
                .phone,
                .pad
            ],
            supportedInterfaceOrientations: [
                .portrait
            ],
            capabilities: [
                .microphone(purposeString: "Torch records your family's stories, with your permission, and keeps them only on this device.")
            ]
        )
    ],
    targets: [
        .executableTarget(
            name: "AppModule",
            path: "."
        )
    ]
)
