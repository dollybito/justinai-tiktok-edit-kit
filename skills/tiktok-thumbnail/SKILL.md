---
name: tiktok-thumbnail
description: Làm thumbnail (ảnh bìa) dọc 9:16 cho video TikTok và YouTube Shorts kiểu JustinAI, cắt một khoảnh khắc đẹp trong chính video (có thẻ tên series hoặc tiêu đề nội dung) rồi chèn câu hook. Dùng khi người dùng nói "làm thumbnail", "ảnh bìa", "cover TikTok", "thumbnail cho Shorts", góp ý sửa thumbnail, gửi ảnh mẫu thumbnail, và ngay sau khi giao một video bằng Skill tiktok-edit.
---

# Thumbnail TikTok và Shorts

Người dùng không biết code: trả lời tiếng Việt, ngắn, không thuật ngữ. Tự chạy hết.

**Dự án**: thư mục đang mở có `scripts/thumbnail.py`; không có thì lấy đường dẫn trong `project_path.txt` cạnh file này. Chạy lệnh từ gốc dự án. Trên Windows thay `.venv/bin/python` bằng `.venv\Scripts\python.exe`.

## Bố cục (mẫu `video_frame`, mặc định duy nhất)
Thumbnail là **một khung hình cắt từ chính video đã dựng** (không phụ đề), giữ nguyên thiết kế trong video: nền, **thẻ tên series** (hoặc tiêu đề nội dung của video) ở trên, người ở dưới. Chèn **câu hook** chữ đen đậm như tiêu đề trong video, từ khoá xanh đậm, đặt ở khoảng trống giữa thẻ và đỉnh đầu (script tự đo, không che mặt). Không chia đôi hình và nền màu, không ô vuông, không logo. Mẫu đầu tiên: thumbnail video Skill ngày 22/12/2026 (`assets/thumbnail_refs/2026-12-22_video_frame.webp` là ảnh mẫu bố cục ban đầu).

Làm thumbnail **sau khi** video đã dựng xong để khung hình giống hệt video.

## Cách làm
1. **Chọn khoảnh khắc**: cảnh có mặt người, đang hiện thẻ tên series hoặc tiêu đề nội dung (thường trong 10 giây đầu), mặt tươi, nhìn máy quay, miệng khép hoặc cười nhẹ, tay có động tác (đẹp nhất là tay chỉ lên phía chữ). Lấy vài khung sạch quanh đó rồi xem, chọn khung nét, tay không bị nhoè:
```bash
.venv/bin/python scripts/build.py --still 7.9 8.2 8.45 --nocap        # ra workspace/still_<giây>.png
```
   Chép khung đã chọn thành `workspace/thumb_frame.png` (ví dụ `still_08.20.png`).
2. **Viết câu hook**: câu hỏi hoặc câu ngắn khơi tò mò, đúng điều video nói, không bịa số, không giật tít. 2 dòng gần bằng nhau, tối đa 8 từ, `|` xuống dòng, từ khoá trong `*...*`. Ví dụ `Giải mã *Skill*|là gì?`.
3. **Dựng**:
```bash
.venv/bin/python scripts/thumbnail.py make '{"image":"workspace/thumb_frame.png","title":"Giải mã *Skill*|là gì?"}'
```
   Khoá khác: `max_fs` (cỡ chữ tối đa), `zone` ([trên, dưới] nếu muốn tự đặt vùng chữ). Khung không có khoảng trống trên đầu thì chọn khung khác; chữ trắng ở ngực (`"place":"chest"`) chỉ là đường lùi vì dễ che miệng.
4. Nhìn `workspace/thumb_check.jpg`: bên trái bản đầy đủ, bên phải lúc nằm trên trang cá nhân. Thu nhỏ vẫn phải đọc được chữ và thấy rõ mặt. Chưa ổn thì sửa, không gửi, không kể.
5. `.venv/bin/python scripts/thumbnail.py deliver` đưa vào `output_final/`, cạnh video. Chỉ giao **một** bản.

Script tự báo LỖI khi chữ ra ngoài phần trang cá nhân còn hiện (giữa 1080x1440, y 240 đến 1680), nằm dưới số lượt xem (góc dưới trái) hoặc quá nhỏ: **đừng tự dời**, đổi khung hoặc rút câu.

## Đăng
- TikTok: lúc đăng, chọn Ảnh bìa rồi Tải lên.
- YouTube Shorts: tải ảnh lên ở mục Hình thu nhỏ trong YouTube Studio, tài khoản phải xác minh số điện thoại.

## Góp ý và mẫu mới
- Quy tắc chung rút ra từ góp ý thì viết một dòng vào mục dưới.
- Người dùng gửi ảnh mẫu khác: lưu vào `assets/thumbnail_refs/`, tạo `assets/thumbnail_templates/<tên tiếng Anh>/` theo mẫu `video_frame`. Học bố cục, còn màu, font là của JustinAI. Xong chạy `.venv/bin/python scripts/sync_skill.py`.

## Quy tắc đã học
- **Kiểu duy nhất từ 23/12/2026**: khoảnh khắc đẹp trong video + thẻ tên series hoặc tiêu đề nội dung + câu hook ở khoảng trống trên đầu. Không còn làm kiểu chia đôi (hình trên, nền xanh dưới), không viền ô vuông, không logo.
- Chọn khung mặt tươi, cười nhẹ, nhìn máy quay; không chọn khung mặt buồn, nhíu mày hay đang nói dở (22/12/2026).
- Dòng tên series viết liền "Claude Vỡ Lòng Cho Dân Văn Phòng", không chèn dấu chấm giữa (22/12/2026).
- Câu hook chữ đen như tiêu đề trong video, không đặt đè lên mặt hay miệng; người nhỏ thì chữ nằm giữa thẻ series và đỉnh đầu (22/12/2026).
- Người trong video nhỏ, còn thumbnail phải dùng người cỡ lớn: lấy khung bằng `PERSON=big HEAD_TOP=930 .venv/bin/python scripts/build.py --still 8.2 --nocap --plan workspace/plan_thumb.json` (bản sao của plan, chỉ dời thẻ series lên y 246), chữ hook ra khoảng 108px (24/12/2026).
- Thumbnail phải cùng màu da và đủ tay như video mới nhất; sửa tách nền hay màu trong video thì làm lại thumbnail (24/12/2026).
- Khung phía trên luôn là thẻ series "AI *Vỡ Lòng*" / "Cho Dân *Văn Phòng*" (nhãn SERIES), y hệt mọi tập; tên nội dung của video không đưa vào khung này, chỉ nằm ở câu hook bên dưới (Justin 24/12/2026).
