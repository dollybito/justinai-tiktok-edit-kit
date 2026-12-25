# Vùng an toàn, vùng bị che trên TikTok và cách đặt chữ, hình

Đo ngày 24/12/2026 từ ảnh chụp điện thoại của Justin (màn dài 19,5:9), khớp 99,5% với khung hình gốc của video. Mọi số tính theo điểm ảnh của video 1080x1920. Số gốc nằm **một chỗ duy nhất** là `scripts/zones.py`; `build.py`, `captions.py`, `sketch.py`, `qc.py` đều lấy từ đó. Đổi số thì đổi ở đó, rồi sửa bảng dưới đây.

## Vùng bị che
| Thứ che | x | y | Lúc nào |
|---|---|---|---|
| Giờ, pin | cả bề ngang | 0 đến 131 | luôn |
| Thanh Following / For You, nút tìm | cả bề ngang | 174 đến 259 | luôn |
| Nhãn LIVE, Story | 412 đến 669 | 287 đến 343 | có lúc |
| Quà nhấp nháy bên trái | 72 đến 231 | 397 đến 560 | có lúc, người xem tắt được |
| Ảnh đại diện | 904 đến 1010 | 997 đến 1100 | luôn |
| Tim, bình luận, lưu, chia sẻ | 918 đến 1010 | 1181 đến 1742 | luôn |
| Đĩa nhạc | 909 đến 1004 | 1795 đến 1888 | luôn |
| Ô bình luận, vị trí, tên kênh, mô tả | 0 đến 900 | 1584 đến 1920 | luôn |
| Hai mép bị cắt | dưới 54 và trên 1026 | cả chiều cao | điện thoại màn dài phóng video cho kín chiều cao |

## Vùng an toàn
- **Chữ và hình chính**: y 270 đến 1550, x 72 đến 918. Cảnh đủ chỗ thì bắt đầu từ y 343 để né luôn nhãn LIVE, Story.
- **Từ y 980 trở xuống**: không đặt chữ quá x 904. Hình phụ (chân người, mặt đất, mép đồ vật) thì được.
- **Chỉ trang trí mới được ra ngoài**: nền, đường mặt đất, tia nhấn. Người xem mất phần đó vẫn hiểu.

## Chỗ đặt của từng kiểu cảnh
| Cảnh | Hình và tiêu đề | Phụ đề (tâm) | Còn lại |
|---|---|---|---|
| Toàn màn hình (`card`) | thu còn 93%, y 339 đến 1345 | 1435 | |
| Có mặt người nói (`cutout`) | thu còn 78%, y 270 đến 1110 | 1201 | dải người y 1280 đến 1920, mặt nằm trên phần mô tả |
| Demo toàn khung (`screenfull`) | màn hình thu còn 93%, y 190 đến 1250 | 1437 | dải bước y 1250 đến 1360 |

Phần hở phía trên (y 0 đến 190) và hai bên màn hình demo tự lấy đúng màu mép màn hình đang quay (`demo_frame` trong `build.py`): trang trắng thì trắng, trang tối thì tối. Không đóng khung (Justin 24/12/2026 đã xem bản đóng khung và chọn để hở). Mép trên bản quay có thanh tab trình duyệt thì cắt bỏ trước, nếu không phần hở sẽ lấy màu thanh đó.

Phần y 190 đến 270 của màn hình demo vẫn nằm dưới thanh menu: chọn đoạn quay mà chỗ đó để trống. Mọi demo đều dùng `screenfull`; `screencard`, `screen`, `split` là kiểu cũ, `build` thấy thì cảnh báo.

## Cách tính
1. **Vẽ luôn theo khung chuẩn**: tiêu đề ở y 208, đáy hình y 1268, giữa x 540. Không tự dời trong file vẽ.
2. **Chọn khoảng trống** của cảnh: `trên` = mép dưới của thứ che phía trên; `dưới` = mép trên phụ đề trừ ít nhất 32px.
3. **Thu**: tỉ lệ = (dưới − trên) / (1268 − 186), không quá 1. Số 186 là đỉnh chữ có dấu của tiêu đề ở y 208.
4. **Dời**: ngang = 540 × (1 − tỉ lệ) để giữ giữa; dọc = trên − 186 × tỉ lệ. Hàm `zones.fit(trên, dưới)` làm sẵn bước 3 và 4.
5. **Phụ đề** một dòng cao khoảng 110px: tâm = đáy hình + 90. Hai dòng thì đáy không được quá y 1550.
6. Tỉ lệ dưới 75% thì chữ bắt đầu nhỏ: bớt nội dung hoặc đổi kiểu cảnh, đừng thu thêm.

## Tự soát
- `sketch.py` phủ sẵn giao diện TikTok lên hình: đỏ luôn che, vàng có lúc che, xám là phần bị cắt. `contact_sheet.jpg` sau khi dựng cũng vậy.
- Xem một khung bất kỳ: `.venv/bin/python scripts/zones.py show <hình hoặc video> [giây]`, ra `workspace/zones_check.jpg`.
- `build` tự đo mọi chữ trong thẻ và hình vẽ, chữ nào bị che thì báo tên thứ che và không cho giao.
- Đọc theo thứ tự: tiêu đề có bị thanh menu đè không, chữ góc phải dưới có vướng nút không, hai mép có mất chữ không, phụ đề có chạm hình không.

## Đo lại khi TikTok đổi giao diện
Người dùng gửi ảnh chụp video đã đăng:
```bash
.venv/bin/python scripts/zones.py measure <ảnh chụp> <video đã đăng> [giây]
```
Lệnh in công thức đổi từ điểm trên ảnh sang điểm trên video. Khớp trên 93% mới tin. Xem ảnh, đọc toạ độ từng nút, đổi sang toạ độ video, sửa `HARD`, `SOFT`, `CROP` trong `zones.py`. Nhiều máy cho số khác nhau thì lấy số rộng hơn. Mới đo trên một máy, nên có ảnh từ máy khác thì đo thêm.
