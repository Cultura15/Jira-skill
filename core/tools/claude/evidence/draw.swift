// Draws the marks for annotate.py. Reads its JSON from stdin.
import AppKit

struct Mark: Decodable { let kind: String; let at: [Double]; let label: String }
struct Spec: Decodable { let source, output, caption, status: String; let marks: [Mark]; let maxWidth: Double }

func stop(_ message: String) -> Never {
    FileHandle.standardError.write(Data("annotate: \(message)\n".utf8))
    exit(1)
}

guard let spec = try? JSONDecoder().decode(Spec.self, from: FileHandle.standardInput.readDataToEndOfFile()) else { stop("bad input") }
guard let data = FileManager.default.contents(atPath: spec.source), let source = NSBitmapImageRep(data: data) else { stop("can't read \(spec.source)") }

let scale = min(1, spec.maxWidth / Double(source.pixelsWide))
let width = (Double(source.pixelsWide) * scale).rounded()
let height = (Double(source.pixelsHigh) * scale).rounded()
let unit = max(11, min(width, height * 1.6) / 60)
let red = NSColor(srgbRed: 0.90, green: 0.12, blue: 0.20, alpha: 1)
let chips: [String: (String, NSColor)] = [
    "pass": ("PASS", NSColor(srgbRed: 0.05, green: 0.48, blue: 0.32, alpha: 1)),
    "fail": ("FAIL", red),
    "judge": ("OWNER TO JUDGE", NSColor(srgbRed: 0.62, green: 0.38, blue: 0.0, alpha: 1)),
]

func text(_ string: String, size: Double, bold: Bool = true) -> NSAttributedString {
    NSAttributedString(string: string, attributes: [.font: NSFont.systemFont(ofSize: size, weight: bold ? .bold : .medium), .foregroundColor: NSColor.white])
}

let pad = unit * 0.7
let chip = chips[spec.status].map { (text($0.0, size: unit), $0.1) }
let chipWidth = chip.map { $0.0.size().width + pad * 2 } ?? 0
let caption = text(spec.caption, size: unit * 1.15, bold: false)
let captionX = pad + (chip == nil ? 0 : chipWidth + pad)
let captionSize = caption.boundingRect(with: NSSize(width: width - captionX - pad, height: 10_000), options: [.usesLineFragmentOrigin]).size
let hasHeader = chip != nil || !spec.caption.isEmpty
let header = hasHeader ? (max(captionSize.height, unit * 1.7) + pad * 2).rounded(.up) : 0

guard let canvas = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(width), pixelsHigh: Int(height + header), bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0),
      let bitmap = NSGraphicsContext(bitmapImageRep: canvas) else { stop("can't make the canvas") }
let cg = bitmap.cgContext
// Top-left origin, so marks use the same coordinates as the screenshot.
cg.translateBy(x: 0, y: height + header)
cg.scaleBy(x: 1, y: -1)
NSGraphicsContext.current = NSGraphicsContext(cgContext: cg, flipped: true)

NSColor(srgbRed: 0.07, green: 0.10, blue: 0.18, alpha: 1).setFill()
NSRect(x: 0, y: 0, width: width, height: height + header).fill()
if hasHeader {
    if let (label, color) = chip {
        let box = NSRect(x: pad, y: pad, width: chipWidth, height: unit * 1.7)
        color.setFill()
        NSBezierPath(roundedRect: box, xRadius: unit * 0.3, yRadius: unit * 0.3).fill()
        label.draw(at: NSPoint(x: box.minX + pad, y: box.midY - label.size().height / 2))
    }
    let spare: Double = unit * 1.7 - Double(captionSize.height)
    let top = pad + max(0, spare / 2)
    caption.draw(with: NSRect(x: captionX, y: top, width: width - captionX - pad, height: captionSize.height), options: [.usesLineFragmentOrigin])
}
source.draw(in: NSRect(x: 0, y: header, width: width, height: height), from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: [.interpolation: NSImageInterpolation.high.rawValue])

func tag(_ number: Int, _ label: String, near point: NSPoint) {
    let string = text(label.isEmpty ? "\(number)" : "\(number)  \(label)", size: unit)
    let size = NSSize(width: string.size().width + pad, height: string.size().height + pad * 0.4)
    let x = min(max(0, point.x), width - size.width)
    let y = min(max(header, point.y), header + height - size.height)
    red.setFill()
    NSBezierPath(roundedRect: NSRect(origin: NSPoint(x: x, y: y), size: size), xRadius: unit * 0.25, yRadius: unit * 0.25).fill()
    string.draw(at: NSPoint(x: x + pad / 2, y: y + pad * 0.2))
}

func stroke(_ path: NSBezierPath) {
    path.lineCapStyle = .round
    path.lineJoinStyle = .round
    path.lineWidth = unit * 0.42
    NSColor.white.setStroke()
    path.stroke()
    path.lineWidth = unit * 0.22
    red.setStroke()
    path.stroke()
}

// Hidden areas first, so a box or label is never covered.
for mark in spec.marks where mark.kind == "hide" {
    NSColor.black.setFill()
    NSRect(x: mark.at[0] * scale, y: mark.at[1] * scale + header, width: mark.at[2] * scale, height: mark.at[3] * scale).insetBy(dx: -1, dy: -1).fill()
}
for (index, mark) in spec.marks.filter({ $0.kind != "hide" }).enumerated() {
    let at = mark.at.map { $0 * scale }
    if mark.kind == "box" {
        let rect = NSRect(x: at[0], y: at[1] + header, width: at[2], height: at[3])
        stroke(NSBezierPath(roundedRect: rect, xRadius: unit * 0.3, yRadius: unit * 0.3))
        tag(index + 1, mark.label, near: NSPoint(x: rect.minX, y: rect.minY - unit * 1.8))
    } else {
        let from = NSPoint(x: at[0], y: at[1] + header), to = NSPoint(x: at[2], y: at[3] + header)
        let angle = atan2(to.y - from.y, to.x - from.x)
        let path = NSBezierPath()
        path.move(to: from)
        path.line(to: to)
        for side in [-0.5, 0.5] {
            path.move(to: to)
            path.line(to: NSPoint(x: to.x - cos(angle + side) * unit * 1.4, y: to.y - sin(angle + side) * unit * 1.4))
        }
        stroke(path)
        tag(index + 1, mark.label, near: NSPoint(x: from.x - unit * 0.6, y: from.y - unit * 0.8))
    }
}

guard let jpeg = canvas.representation(using: .jpeg, properties: [.compressionFactor: 0.75]) else { stop("can't make the jpg") }
do { try jpeg.write(to: URL(fileURLWithPath: spec.output)) } catch { stop("can't write \(spec.output)") }
print("\(spec.output) · \(canvas.pixelsWide)x\(canvas.pixelsHigh) · \(jpeg.count / 1024) KB")
