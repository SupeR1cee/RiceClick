import AppKit
import Foundation

// Inspect the packaged assets, including the small Finder sizes. Smaller plates
// can snap to whole pixels. A shadow that fills the corners is never expected.
let resources = URL(fileURLWithPath: CommandLine.arguments[1]).appendingPathComponent("Contents/Resources")
let temp = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
try FileManager.default.createDirectory(at: temp, withIntermediateDirectories: false)
defer { try? FileManager.default.removeItem(at: temp) }
func inspect(_ file: URL, plate: Bool) throws -> Int {
    let src = NSBitmapImageRep(data: try Data(contentsOf: file))!
    let w = src.pixelsWide
    let h = src.pixelsHigh
    precondition(w == h && src.hasAlpha)
    for (x, y) in [(0, 0), (0, h - 1), (w - 1, 0), (w - 1, h - 1)] {
        precondition(src.colorAt(x: x, y: y)!.alphaComponent < 0.01, file.lastPathComponent)
    }
    var minX = w
    var maxX = 0
    var open = 0
    var total = 0
    for y in stride(from: 0, to: h, by: max(1, h / 200)) {
        for x in stride(from: 0, to: w, by: max(1, w / 200)) {
            let alpha = src.colorAt(x: x, y: y)!.alphaComponent
            total += 1
            if alpha < 0.1 { open += 1 }
            if alpha > 0.95 {
                minX = min(minX, x)
                maxX = max(maxX, x)
            }
        }
    }
    let fraction = Double(open) / Double(total)
    precondition(fraction > 0.21 && fraction < 0.80)
    let width = Double(maxX - minX + 1) / Double(w)
    if plate { precondition(width > 0.74 && width < 0.87) } else { precondition(width > 0.85 && w >= 512) }
    return w
}
_ = try inspect(resources.appendingPathComponent("Mascot.png"), plate: false)
let iconset = temp.appendingPathComponent("app.iconset")
let task = Process()
task.executableURL = URL(fileURLWithPath: "/usr/bin/iconutil")
task.arguments = [
    "-c", "iconset", resources.appendingPathComponent("RiceClickApp.icns").path, "-o", iconset.path,
]
try task.run()
task.waitUntilExit()
precondition(task.terminationStatus == 0)
for point in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let suffix = scale == 2 ? "@2x" : ""
        let width = try inspect(
            iconset.appendingPathComponent("icon_\(point)x\(point)\(suffix).png"), plate: true)
        precondition(width == point * scale)
    }
}
print("PASS transparent in-app artwork and all 10 packaged app-icon resolutions")
