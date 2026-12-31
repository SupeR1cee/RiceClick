import AppKit

// Lay out the transparent source inside the macOS icon plate. Source stays untouched.
let base = URL(fileURLWithPath: "src/assets", isDirectory: true)
let mascot = NSImage(contentsOf: base.appendingPathComponent("Mascot.png"))!
let iconset = base.appendingPathComponent("RiceBox.iconset", isDirectory: true)
try FileManager.default.createDirectory(at: iconset, withIntermediateDirectories: true)
for points in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let n = points * scale
        let bmp = NSBitmapImageRep(
            bitmapDataPlanes: nil, pixelsWide: n, pixelsHigh: n, bitsPerSample: 8, samplesPerPixel: 4,
            hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        let g = NSGraphicsContext(bitmapImageRep: bmp)!
        NSGraphicsContext.current = g
        let ctx = g.cgContext
        let pixelScale = CGFloat(n) / 1024
        ctx.scaleBy(x: pixelScale, y: pixelScale)
        g.imageInterpolation = .high
        let rect = NSRect(x: 100, y: 100, width: 824, height: 824)
        let plate = NSBezierPath(roundedRect: rect, xRadius: 182, yRadius: 182)
        ctx.saveGState()
        // Quartz interprets shadow offsets and blur in device space.
        // Omit the shadow entirely on the smallest Finder representations.
        if n >= 64 {
            ctx.setShadow(
                offset: CGSize(width: 0, height: -10 * pixelScale), blur: 17 * pixelScale,
                color: NSColor.black.withAlphaComponent(0.23).cgColor)
        }
        NSColor.white.setFill()
        plate.fill()
        ctx.restoreGState()
        NSGradient(
            starting: NSColor(srgbRed: 0.985, green: 0.997, blue: 1, alpha: 1),
            ending: NSColor(srgbRed: 0.84, green: 0.92, blue: 1, alpha: 1))!
            .draw(in: plate, angle: -90)
        NSColor.white.withAlphaComponent(0.85).setStroke()
        NSBezierPath(roundedRect: rect.insetBy(dx: 4, dy: 4), xRadius: 179, yRadius: 179).applyStroke()
        let side: CGFloat = n <= 64 ? 752 : 710
        mascot.draw(in: NSRect(x: (1024 - side) / 2, y: (1024 - side) / 2 + 2, width: side, height: side))
        NSGraphicsContext.current = nil
        let name = "icon_\(points)x\(points)" + (scale == 2 ? "@2x" : "") + ".png"
        try bmp.representation(using: .png, properties: [:])!.write(to: iconset.appendingPathComponent(name))
    }
}
extension NSBezierPath {
    func applyStroke() {
        lineWidth = 7
        stroke()
    }
}
