// eyes.swift <dir> - every face in every <dir>/*.jpg (sorted by name) with its gaze measures, Apple Vision
// (VNDetectFaceRectanglesRequest revision 3 for yaw/pitch/roll, VNDetectFaceLandmarksRequest for the eye contours and
// pupils). Per eye: the pupil's offset from the eye contour's centre in eye widths, Vision's pupil (`v`) and the
// darkest-pixel iris centroid inside the contour (`d`, x right / y down in the image), and the opening (contour height
// / width, low = closed). Prints JSON [{"f": "00001.jpg", "faces": [{"r": [x, y, w, h] (frame fractions, top-left),
// "yaw", "pitch", "roll" (degrees, null when Vision gives none), "conf", "eyes": [{"v": [dx, dy], "d": [dx, dy] | null,
// "open": h/w, "w": eye width px}, ...] (image-left eye first), "id": the person, "link": feature-print distance to
// them}]}]. The person: the face crop's VNGenerateImageFeaturePrintRequest joins the nearest earlier person within LINK
// (0.7 similarity threshold), otherwise start a new identity for this recording.
import CoreGraphics
import Foundation
import ImageIO
import Vision

guard CommandLine.arguments.count == 2 else {
    FileHandle.standardError.write("usage: swift eyes.swift <dir>\n".data(using: .utf8)!)
    exit(2)
}
let dir = URL(fileURLWithPath: CommandLine.arguments[1])
let files = try FileManager.default.contentsOfDirectory(atPath: dir.path).filter { $0.hasSuffix(".jpg") }.sorted()

// 8-bit grey copy of the image, row 0 = top
func grey(_ img: CGImage) -> (buf: [UInt8], w: Int, h: Int) {
    let w = img.width, h = img.height
    var buf = [UInt8](repeating: 0, count: w * h)
    buf.withUnsafeMutableBytes { p in
        let ctx = CGContext(data: p.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w,
                            space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue)!
        ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
    }
    return (buf, w, h)
}

func inside(_ p: CGPoint, _ poly: [CGPoint]) -> Bool {
    var c = false, j = poly.count - 1
    for i in 0..<poly.count {
        let a = poly[i], b = poly[j]
        if (a.y > p.y) != (b.y > p.y), p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x { c.toggle() }
        j = i
    }
    return c
}

let f3 = { (x: Double) in String(format: "%.4f", x) }
let deg = { (n: NSNumber?) -> String in n.map { String(format: "%.1f", $0.doubleValue * 180 / .pi) } ?? "null" }

// one eye: contour + pupil in image px (top-left origin)
func eye(_ contour: [CGPoint], _ pupil: CGPoint?, _ g: (buf: [UInt8], w: Int, h: Int)) -> String? {
    guard contour.count >= 4 else { return nil }
    let xs = contour.map(\.x), ys = contour.map(\.y)
    let x0 = xs.min()!, x1 = xs.max()!, y0 = ys.min()!, y1 = ys.max()!
    let ew = x1 - x0, eh = y1 - y0
    guard ew >= 3 else { return nil }
    let cx = (x0 + x1) / 2, cy = (y0 + y1) / 2
    let v = pupil.map { "[\(f3(Double(($0.x - cx) / ew))),\(f3(Double(($0.y - cy) / ew)))]" } ?? "null"
    // darkest 25 % of the pixels inside the contour (the iris and pupil), their centroid
    var px: [(Int, CGFloat, CGFloat)] = []
    for y in max(0, Int(y0))...min(g.h - 1, Int(y1.rounded(.up))) {
        for x in max(0, Int(x0))...min(g.w - 1, Int(x1.rounded(.up))) {
            let p = CGPoint(x: CGFloat(x) + 0.5, y: CGFloat(y) + 0.5)
            if inside(p, contour) { px.append((Int(g.buf[y * g.w + x]), p.x, p.y)) }
        }
    }
    var d = "null"
    if px.count >= 6 {
        px.sort { $0.0 < $1.0 }
        let k = max(3, px.count / 4), dark = px.prefix(k)
        let mx = dark.reduce(0) { $0 + $1.1 } / CGFloat(k), my = dark.reduce(0) { $0 + $1.2 } / CGFloat(k)
        d = "[\(f3(Double((mx - cx) / ew))),\(f3(Double((my - cy) / ew)))]"
    }
    return "{\"v\":\(v),\"d\":\(d),\"open\":\(f3(Double(eh / ew))),\"w\":\(f3(Double(ew)))}"
}

let LINK: Float = 0.7, KEEP = 40
var people: [[VNFeaturePrintObservation]] = []
// the person a face crop belongs to (index into people) and its distance to them
func person(_ img: CGImage, _ b: CGRect) -> (Int, Float) {
    let W = CGFloat(img.width), H = CGFloat(img.height), side = max(b.width * W, b.height * H)
    let r = CGRect(x: b.midX * W - side / 2, y: (1 - b.midY) * H - side / 2, width: side, height: side).intersection(CGRect(x: 0, y: 0, width: W, height: H))
    let q = VNGenerateImageFeaturePrintRequest()
    q.imageCropAndScaleOption = .scaleFill
    guard let c = img.cropping(to: r), (try? VNImageRequestHandler(cgImage: c, options: [:]).perform([q])) != nil, let fp = q.results?.first else { return (-1, 0) }
    var best = (-1, Float.infinity)
    for (k, members) in people.enumerated() {
        for m in members { var d: Float = 0; if (try? fp.computeDistance(&d, to: m)) != nil, d < best.1 { best = (k, d) } }
    }
    if best.0 >= 0, best.1 < LINK {
        people[best.0].append(fp)
        if people[best.0].count > KEEP { people[best.0].remove(at: 1) } // keep the first crop and the latest ones
        return best
    }
    people.append([fp])
    return (people.count - 1, 0)
}

var out: [String] = []
for f in files {
    autoreleasepool {
    var faces: [String] = []
    if let src = CGImageSourceCreateWithURL(dir.appendingPathComponent(f) as CFURL, nil),
       let img = CGImageSourceCreateImageAtIndex(src, 0, nil) {
        let W = CGFloat(img.width), H = CGFloat(img.height)
        let rects = VNDetectFaceRectanglesRequest()
        if #available(macOS 12.0, *) { rects.revision = VNDetectFaceRectanglesRequestRevision3 }
        let handler = VNImageRequestHandler(cgImage: img, options: [:])
        try? handler.perform([rects])
        let found = rects.results ?? []
        if !found.isEmpty {
            let marks = VNDetectFaceLandmarksRequest()
            marks.inputFaceObservations = found
            try? handler.perform([marks])
            let g = grey(img)
            for o in marks.results ?? [] {
                // the rectangle request's observation of the same face (results need not keep the input order)
                let base = found.min { hypot($0.boundingBox.midX - o.boundingBox.midX, $0.boundingBox.midY - o.boundingBox.midY) <
                    hypot($1.boundingBox.midX - o.boundingBox.midX, $1.boundingBox.midY - o.boundingBox.midY) } ?? o
                let b = o.boundingBox, size = CGSize(width: W, height: H)
                let flip = { (pts: [CGPoint]) in pts.map { CGPoint(x: $0.x, y: H - $0.y) } }
                var eyes: [String] = []
                if let lm = o.landmarks {
                    let pairs: [(VNFaceLandmarkRegion2D?, VNFaceLandmarkRegion2D?)] = [(lm.leftEye, lm.leftPupil), (lm.rightEye, lm.rightPupil)]
                    var parsed: [(CGFloat, String)] = []
                    for (e, p) in pairs {
                        guard let e else { continue }
                        let c = flip(e.pointsInImage(imageSize: size))
                        let pp = p.flatMap { flip($0.pointsInImage(imageSize: size)).first }
                        if let s = eye(c, pp, g) { parsed.append((c.map(\.x).reduce(0, +) / CGFloat(c.count), s)) }
                    }
                    eyes = parsed.sorted { $0.0 < $1.0 }.map(\.1)
                }
                let r = String(format: "[%.5f,%.5f,%.5f,%.5f]", b.minX, 1 - b.maxY, b.width, b.height)
                let (id, link) = person(img, b)
                faces.append("{\"id\":\(id),\"link\":\(f3(Double(link))),\"r\":\(r),\"yaw\":\(deg(base.yaw)),\"pitch\":\(deg(base.pitch)),\"roll\":\(deg(base.roll)),\"conf\":\(f3(Double(o.confidence))),\"eyes\":[\(eyes.joined(separator: ","))]}")
            }
        }
    }
    out.append("{\"f\":\"\(f)\",\"faces\":[\(faces.joined(separator: ","))]}")
    }
}
print("[" + out.joined(separator: ",") + "]")

