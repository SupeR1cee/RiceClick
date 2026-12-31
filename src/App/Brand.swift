import AppKit

enum Brand {
    static let icon: NSImage = {
        var url = Bundle.main.url(forResource: "Mascot", withExtension: "png")
        #if DEBUG
            if url == nil { url = URL(fileURLWithPath: "src/assets/Mascot.png") }
        #endif
        let im = url.flatMap { NSImage(contentsOf: $0) } ?? NSApp.applicationIconImage!
        im.size = NSSize(width: 64, height: 64)
        return im
    }()
}
