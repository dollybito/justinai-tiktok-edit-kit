# Cách vẽ tay cho `draw` và `world`

Đọc trước khi vẽ. Luật chung (một kiểu vẽ, mỗi câu một hình, không lặp) nằm trong SKILL.md. Nét mặt, sức nặng, tiếng: `acting.md`.

## 1. Nét và màu (Justin chốt 24/12/2026)
- Nét bút lông mực đen dày mảnh, hơi lệch, nét viền chính 12 đến 18px. Mực đen + lime + xám ấm trên giấy ngà #F8F6F0, màu đổ lệch khỏi nét, 1 đến 2 mảng đen đặc mỗi cảnh.
- Một người làm một việc với một món đồ phóng to. Nét tự vẽ rồi màu đổ vào, hình đứng yên vẫn rung nhẹ, người và đồ đang cầm diễn 12 hình mỗi giây (chất stop motion, Justin chốt lại 02/01/2027), đừng làm mượt hơn. Chữ vẫn Plus Jakarta Sans. Vẽ mới, không chép hình trong ảnh mẫu.
- Đoạn `cutout` đặt `"bg":"paper"`.

## 2. Bút (`"ink": true` trong `vars`)
`Ink()` (`I.s` nét, `I.f` mảng màu, `I.b` hình kín), `ibx` hộp, `itg` thẻ chữ, `iln` dòng chữ giả, `gnd` đất, `rays` tia nhấn, `star4`; bút cũ `R P C TB` tự ra nét tay. Phần tử động dùng `.set()`, `.pr()`, không `setAttribute("d")`.

## 3. Người
`HU(p,{who,x,y,s})`, `act()` để diễn theo lời. Tư thế ghi bằng `L`, `R` (điểm cổ tay), `fl`, `fr` (bàn chân), `turn` 0 nhìn thẳng, 1 nhìn nghiêng; cú pháp nằm ngay trên `HU` trong template. Người mũi nhọn, mắt vạch cong, tay to.

| `who` | Là ai |
|---|---|
| `mai` | kế toán, búi tóc |
| `hung` | trưởng phòng hói, bụng to |
| `linh` | marketing, tóc dài |
| `tuan` | giao hàng, mũ lưỡi trai |
| `basau` | bà lớn tuổi |
| `khoa` | lập trình, tai nghe |
| `an` | thiết kế, tóc xù, da nâu |
| `nam` | thợ, áo yếm |
| `sara` | tư vấn, khăn trùm |
| `duc` | nhiếp ảnh, mũ len, râu đen |
| `vy` | năng động, đuôi ngựa |
| `chuquan` | tạp dề, ria |
| `kysu` | mũ bảo hộ |
| `WORKER` | nhân viên văn phòng chung, dùng ít |
| `haiku`, `sonnet`, `opus`, `fable` | chỉ khi nói về đúng model: Haiku hoodie lime tóc xoăn, Sonnet tóc bob sơ mi trắng, Opus vest đen cà vạt lime, Fable râu, kính |

Hình từng người: `characters.jpg`. Cảnh đông người thì mỗi người một kiểu. Thiếu kiểu nào thì ghép bằng `look:{hair,nose,top,pants,bw,…}` hoặc vẽ thêm vào `CAST` trong `ink.js`.

## 4. Chuyển động người (Justin chê tay "hơi dại, có cái lùi phía sau")
- Mỗi động tác có lấy đà, làm, theo đà, lắng nhẹ. Mắt và đầu đi trước, rồi thân, vai, khuỷu, cổ tay. Tay vung theo vòng cung của khớp, không trượt thẳng.
- Nhìn thẳng: hai tay ở trước thân, khuỷu chúc xuống. Nhìn nghiêng: khuỷu chỉ gập về phía trước. Không để tay che mặt, không quét ngang người đứng cạnh.
- Thẻ, artifact vẽ phẳng, nhìn thẳng, không nghiêng, không ép bẹp. Luật vật lý và cách khai `prop`: `acting.md` mục 3b.
- Tay cầm vật thì khoá vào vật (`q.Lk`, `q.Rk`), vật rơi vào tay thì người nhún (`dip`). Đi, chạy dùng `walk` hoặc `stride` để chân không trượt.
- Trước khi dựng: xem dải khung cách nhau 0,1 giây của từng động tác; khớp không nhảy quá 85px mỗi khung. `scripts/joints.py` tự bắt lỗi.
- Máy bay, xe, chim, người chạy: mũi quay về hướng đang đi, cánh và đuôi chúc về phía sau; xem 3 khung liên tiếp trước khi dựng (27/12/2026).
