# Video Editor: edit video TikTok cho JustinAI

Thư mục này chỉ dùng để edit video TikTok dọc 9:16 cho kênh JustinAI. Mọi yêu cầu về video ở đây ("làm video này đi", "dựng thử", góp ý theo giây, học motion mới) đều dùng Skill `tiktok-edit`: mở Skill trước, rồi làm theo các bước trong đó. Thumbnail (ảnh bìa) dùng Skill riêng `tiktok-thumbnail`; giao video nào thì làm luôn thumbnail cho video đó.

## Người dùng
- Có thể không biết code. Trả lời tiếng Việt, ngắn, không dùng thuật ngữ. Tự chạy lệnh, không bắt người dùng chạy.
- Không phải lúc nào cũng quay màn hình, đôi khi tự chuẩn bị source. Có gì trong `input_raw/` thì dựng từ đó, không đòi quay Cap.
- Máy Windows: mọi lệnh `.venv/bin/python` trong Skill đổi thành `.venv/Scripts/python.exe`.

## Thư mục
- `input_raw/`: video quay mặt, file lời đọc, màn hình Cap (nếu có), `links.txt` (nếu có). Không sửa, không xoá file ở đây.
- `input_raw/source/`: hình và clip người dùng tự chuẩn bị. `input_raw/thumbnail/`: ảnh muốn dùng cho thumbnail (nếu có).
- `output_final/`: nơi duy nhất chứa video thành phẩm. Nằm ngay ngoài: **một** video đang làm và thumbnail của nó, là bản đã tự kiểm tra kỹ và đạt. Đã chốt thì vào thư mục tháng: `<năm-tháng>/videos/`, `<năm-tháng>/thumbnails/` (cùng tên `<ngày>_ten-video`), còn `<năm-tháng>/source/` giữ video gốc và file dựng. `<năm-tháng>/drafts/` giữ bản cũ đã có bản mới thay. Không tự xoá, trừ quy trình Google Drive trong mục Lưu trữ của Skill khi người dùng đã cho phép. Bản thử chưa đạt không đưa vào đây, không lưu, không gửi người dùng.
- `assets/brand_kit/`: màu, font, logo JustinAI. `assets/motion_refs/`: video mẫu để học. `assets/motion_templates/`: kho hiệu ứng đã dựng. `assets/thumbnail_refs/`, `assets/thumbnail_templates/`: ảnh mẫu và mẫu thumbnail.
- Thư mục mới luôn đặt tên tiếng Anh.
- `workspace/`, `scripts/`, `.venv/`, `.tools/`: phần máy dùng.

## Luôn giữ
- Người dùng nói "chốt video này" thì lưu trữ theo mục Lưu trữ của Skill. Tự đặt tên cho dễ tìm, không hỏi lại.
- Không bao giờ dùng nhạc nền, chỉ dùng hiệu ứng âm thanh.
- Quy tắc học từ góp ý ghi vào Skill bằng `scripts/learn_rule.py`, không ghi vào file này.
- Không đổi tên hay di chuyển thư mục này: công cụ bên trong ghi nhớ vị trí. Nếu phải chuyển, chạy lại `install.py` của bộ công cụ với thư mục mới.
