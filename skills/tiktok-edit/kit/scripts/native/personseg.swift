// Tách người khỏi nền bằng Vision của macOS. Đọc khung BGRA (w*h*4) từ stdin, trả mặt nạ xám (w*h) ra stdout.
// personseg <w> <h>
import Foundation; import Vision; import CoreImage; import CoreVideo
let a = CommandLine.arguments; let w = Int(a[1])!, h = Int(a[2])!
let inp = FileHandle.standardInput, out = FileHandle.standardOutput
let ctx = CIContext(options: [.workingColorSpace: NSNull()])
let req = VNGeneratePersonSegmentationRequest(); req.qualityLevel = .accurate; req.outputPixelFormat = kCVPixelFormatType_OneComponent8
var pb: CVPixelBuffer?; CVPixelBufferCreate(nil, w, h, kCVPixelFormatType_32BGRA, nil, &pb)
var mb: CVPixelBuffer?; CVPixelBufferCreate(nil, w, h, kCVPixelFormatType_OneComponent8, nil, &mb)
let n = w * h * 4
while true {
  var d = Data(); while d.count < n { let c = inp.readData(ofLength: n - d.count); if c.isEmpty { exit(0) }; d.append(c) }
  CVPixelBufferLockBaseAddress(pb!, []); let base = CVPixelBufferGetBaseAddress(pb!)!, rb = CVPixelBufferGetBytesPerRow(pb!)
  d.withUnsafeBytes { p in for y in 0..<h { memcpy(base + y * rb, p.baseAddress! + y * w * 4, w * 4) } }
  CVPixelBufferUnlockBaseAddress(pb!, [])
  try! VNImageRequestHandler(cvPixelBuffer: pb!).perform([req])
  let m = CIImage(cvPixelBuffer: req.results!.first!.pixelBuffer)
  let s = m.transformed(by: CGAffineTransform(scaleX: CGFloat(w) / m.extent.width, y: CGFloat(h) / m.extent.height))
  ctx.render(s, to: mb!)
  CVPixelBufferLockBaseAddress(mb!, .readOnly); let mbase = CVPixelBufferGetBaseAddress(mb!)!, mrb = CVPixelBufferGetBytesPerRow(mb!)
  var o = Data(count: w * h); o.withUnsafeMutableBytes { q in for y in 0..<h { memcpy(q.baseAddress! + y * w, mbase + y * mrb, w) } }
  CVPixelBufferUnlockBaseAddress(mb!, .readOnly); out.write(o)
}
