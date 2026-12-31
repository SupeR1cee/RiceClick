import AppKit
import CoreImage
import CoreText
import Foundation
import ImageIO
import PDFKit
import UniformTypeIdentifiers
import Vision

struct LocalError: Error {
    let detail: String
    init(_ s: String) { detail = s }
}
func output(_ x: Any) throws {
    FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: x))
}
func png(_ image: CGImage, _ url: URL) throws {
    guard let out = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil)
    else { throw LocalError("Cannot write PNG") }
    CGImageDestinationAddImage(out, image, nil)
    if !CGImageDestinationFinalize(out) { throw LocalError("PNG write failed") }
}
func pdfFromText(_ text: String, _ out: URL) throws -> Int {
    var page = CGRect(x: 0, y: 0, width: 595, height: 842)
    guard let ctx = CGContext(out as CFURL, mediaBox: &page, nil) else {
        throw LocalError("Cannot write PDF")
    }
    let style = NSMutableParagraphStyle()
    style.lineBreakMode = .byCharWrapping
    style.lineSpacing = 4
    style.paragraphSpacing = 7
    let str = NSAttributedString(
        string: text, attributes: [.font: NSFont.systemFont(ofSize: 12), .paragraphStyle: style])
    let framesetter = CTFramesetterCreateWithAttributedString(str)
    let path = CGPath(rect: page.insetBy(dx: 44, dy: 48), transform: nil)
    var start = 0
    var count = 0
    while start < str.length {
        let frame = CTFramesetterCreateFrame(framesetter, CFRange(location: start, length: 0), path, nil)
        let visible = CTFrameGetVisibleStringRange(frame)
        if visible.length < 1 || count >= 500 { throw LocalError("Text cannot fit in 500 pages") }
        ctx.beginPDFPage(nil)
        ctx.textMatrix = .identity
        CTFrameDraw(frame, ctx)
        ctx.endPDFPage()
        start += visible.length
        count += 1
    }
    ctx.closePDF()
    return count
}
func main() throws {
    let a = CommandLine.arguments
    guard a.count >= 3 else { throw LocalError("Missing input") }
    let url = URL(fileURLWithPath: a[2])
    let kind = a[1]
    let dst = URL(fileURLWithPath: a.count > 3 ? a[3] : "/dev/null")
    if kind == "textpdf" {
        let n = try pdfFromText(String(contentsOf: url, encoding: .utf8), dst)
        try output(["pages": n])
        return
    }
    if kind == "pdf" || kind == "pages" {
        guard let pdf = PDFDocument(url: url), !pdf.isLocked else {
            throw LocalError("Locked or invalid PDF")
        }
        guard pdf.pageCount <= 500 else { throw LocalError("PDF exceeds 500 pages") }
        if kind == "pdf" {
            try output(["text": String((pdf.string ?? "").prefix(2_000_000)), "pages": pdf.pageCount])
            return
        }
        let edge = CGFloat(Int(a.last ?? "") ?? 1600)
        for i in 0..<pdf.pageCount {
            try autoreleasepool {
                guard let page = pdf.page(at: i) else { throw LocalError("Missing page") }
                let size = page.bounds(for: .mediaBox).size
                guard size.width > 0, size.height > 0 else { throw LocalError("Invalid PDF bounds") }
                let scale = edge / max(size.width, size.height)
                let thumb = page.thumbnail(
                    of: NSSize(width: size.width * scale, height: size.height * scale), for: .mediaBox)
                guard let cg = thumb.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
                    throw LocalError("Unable to render PDF")
                }
                try png(cg, dst.appendingPathComponent(String(format: "%04d.png", i + 1)))
            }
        }
        try output(["pages": pdf.pageCount])
        return
    }
    if kind == "normalize" {
        guard let input = CGImageSourceCreateWithURL(url as CFURL, nil),
            let cg = CGImageSourceCreateThumbnailAtIndex(
                input, 0,
                [
                    kCGImageSourceCreateThumbnailFromImageAlways: true,
                    kCGImageSourceCreateThumbnailWithTransform: true,
                    kCGImageSourceThumbnailMaxPixelSize: 12000,
                ] as CFDictionary)
        else { throw LocalError("Invalid HEIC / HEIF") }
        try png(cg, dst)
        try output(["ok": true])
        return
    }
    let handler = VNImageRequestHandler(url: url)
    if kind == "cut" {
        let request = VNGenerateForegroundInstanceMaskRequest()
        try handler.perform([request])
        guard let observation = request.results?.first, !observation.allInstances.isEmpty else {
            throw LocalError("No foreground subject detected")
        }
        let buffer = try observation.generateMaskedImage(
            ofInstances: observation.allInstances, from: handler, croppedToInstancesExtent: false)
        let im = CIImage(cvPixelBuffer: buffer)
        guard let cg = CIContext().createCGImage(im, from: im.extent) else {
            throw LocalError("Unable to render mask")
        }
        try png(cg, dst)
        try output(["ok": true])
        return
    }
    if kind == "qr" {
        let req = VNDetectBarcodesRequest()
        req.symbologies = [.qr]
        try handler.perform([req])
        try output(["codes": (req.results ?? []).compactMap { $0.payloadStringValue }])
        return
    }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.recognitionLanguages = ["zh-Hans", "zh-Hant", "en-US"]
    req.usesLanguageCorrection = true
    let face = VNDetectFaceRectanglesRequest()
    let requests: [VNRequest] = kind == "mask" ? [req, face] : [req]
    try handler.perform(requests)
    func rect(_ r: CGRect) -> [CGFloat] { [r.minX, 1 - r.maxY, r.width, r.height] }
    let items: [[String: Any]] = (req.results ?? [])
        .compactMap { ob in
            guard let t = ob.topCandidates(1).first else { return nil }
            return ["text": t.string, "rect": rect(ob.boundingBox), "confidence": t.confidence]
        }
    try output(["items": items, "faces": (face.results ?? []).map { rect($0.boundingBox) }])
}
do { try main() } catch {
    FileHandle.standardError.write(Data(((error as? LocalError)?.detail ?? error.localizedDescription).utf8))
    exit(1)
}
