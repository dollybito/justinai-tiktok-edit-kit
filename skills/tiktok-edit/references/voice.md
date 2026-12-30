# Giọng: các mức đã chốt

Tất cả nằm trong `scripts/join_takes.py`. Chỉ đổi khi Justin góp ý về giọng.

## 1. Khử vang (Justin 24 và 27/12/2026)
- Khử vang (WPE), rồi dùng bản tách giọng `voiceiso` làm khuôn hạ vang mềm trên chính giọng thật, giữ lại 6% hơi phòng và hạ đuôi vang mạnh hơn 1.3 lần (`FLOOR`, `DRY`; bản 12% bị chê còn hơi vang), rồi trả lại dải cao trên 2 kHz (`shape`).
- Không lấy thẳng bản tách 100% (nghe bí, như có mảng chắn), không trộn lại tiếng gốc 25% (còn vang).

## 2. Cắt quãng nghỉ cho khỏi giật (Justin 31/12/2026)
- `scripts/tighten.py`: bớt được dưới 0,1 giây thì để nguyên.
- Chỉ cắt **sau khi đuôi từ đã tắt hẳn**: bỏ phần lặng ngay trước từ sau (chừa 0,09 giây), không cắt sát từ trước. Hai bên nối chồng mềm 50 ms. Khoảng lặng phải còn chút hơi phòng (`room`).
- Hai mép mỗi nhát cắt phải nhỏ hơn giọng ít nhất 35 dB, đo bằng `scripts/joincheck.py workspace/takes/pick.json`; mép to hơn là nghe giật, dời hoặc bỏ nhát đó.
