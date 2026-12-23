// Tách giọng nói khỏi tiếng vang và tạp âm bằng bộ lọc "Voice Isolation" có sẵn trong macOS (AUSoundIsolation).
// voiceiso <vào.wav> <ra.wav> [mức 0-100]
import AVFoundation
import AudioToolbox

let a = CommandLine.arguments
guard a.count >= 3 else { print("dùng: voiceiso in.wav out.wav [mix]"); exit(2) }
let mix = a.count > 3 ? Float(a[3]) ?? 100 : 100
let inF = try AVAudioFile(forReading: URL(fileURLWithPath: a[1]))
let fmt = inF.processingFormat
let desc = AudioComponentDescription(componentType: kAudioUnitType_Effect, componentSubType: 0x766f6973 /* vois */,
                                     componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0)
guard AudioComponentFindNext(nil, [desc]) != nil else { print("KHÔNG CÓ bộ lọc Voice Isolation trên máy này"); exit(3) }
let eng = AVAudioEngine(); let player = AVAudioPlayerNode(); let fx = AVAudioUnitEffect(audioComponentDescription: desc)
eng.attach(player); eng.attach(fx)
eng.connect(player, to: fx, format: fmt); eng.connect(fx, to: eng.mainMixerNode, format: fmt)
// tham số: 0 = mức trộn (wet/dry) theo phần trăm
if let p = fx.auAudioUnit.parameterTree?.allParameters { for q in p { print("param", q.address, q.displayName, q.minValue, q.maxValue, q.value) }
  if let w = p.first(where: { $0.displayName.lowercased().contains("mix") || $0.displayName.lowercased().contains("wet") }) { w.value = mix }
  if a.count > 4, let t = p.first(where: { $0.address == 1 }) { t.value = Float(a[4]) ?? 1 } }
try eng.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 4096)
try eng.start(); player.scheduleFile(inF, at: nil); player.play()
do {   // khối riêng: macOS < 15 không có close(), file tự đóng khi ra khỏi khối
let out = try AVAudioFile(forWriting: URL(fileURLWithPath: a[2]), settings: fmt.settings)
let buf = AVAudioPCMBuffer(pcmFormat: eng.manualRenderingFormat, frameCapacity: 4096)!
var ok = 0, other = 0
let total = inF.length + Int64(fmt.sampleRate)   // thêm 1 giây cho phần đuôi
while eng.manualRenderingSampleTime < total {
  let n = AVAudioFrameCount(min(Int64(4096), total - eng.manualRenderingSampleTime))
  let st = try eng.renderOffline(n, to: buf)
  switch st {
  case .success: try out.write(from: buf); ok += 1
  case .error: print("lỗi khi xử lý"); exit(4)
  default: other += 1; if other > 2000 { print("không chạy được, trạng thái", st.rawValue); exit(5) }
  }
}
print("khung", ok, "bỏ", other)
}
print("xong")
