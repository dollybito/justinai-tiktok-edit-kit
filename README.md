# Bộ edit video TikTok JustinAI

Bộ công cụ cho Claude Code tự dựng video TikTok dọc 9:16 từ video quay mặt: cắt ghép, phụ đề động, thẻ chữ, biểu đồ, minh hoạ vẽ tay (bút lông mực đen và lime, có dàn nhân vật), hiệu ứng âm thanh (không nhạc nền), kèm thumbnail. Theo đúng thương hiệu JustinAI.

Chạy được trên **Mac** và **Windows**.

## Cài đặt
Mở Claude Code (Code tab trong app Claude) và dán:

> Cài bộ công cụ này cho tôi theo file INSTALL.md: <link kho GitHub này>

Claude tự làm hết. Lần đầu tải khoảng 3 GB và mất 10 đến 30 phút.

## Dùng
1. Mở thư mục làm việc vừa cài (mặc định `Claude Code/Video Editor` trong thư mục người dùng) bằng Claude Code.
2. Thả video quay mặt vào `input_raw/`. Hình, clip tự chuẩn bị thì vào `input_raw/source/`.
3. Nói: **"edit video TikTok"**. Claude gửi 2 hướng kèm hình phác để chọn, rồi bảng hình từng cảnh để duyệt, sau đó dựng, tự kiểm tra và gửi một bản kèm thumbnail. Muốn nhanh thì nói **"làm luôn"**.
4. Góp ý theo giây ("giây 12 chữ to hơn"). Ưng rồi thì nói **"chốt video này"**.

Video xong nằm trong `output_final/`, chia theo tháng.

Muốn lưu lên Google Drive cho nhẹ máy (chỉ Mac): nói **"nối Google Drive giúp tôi"**. Từ đó mỗi lần chốt, Claude đưa hết lên Drive, so từng file; bạn cho phép thì mới xoá file nặng trên máy.

## Mới (02/01/2027): chuyển động đúng vật lý
- **Có lực mới có chuyển động**: tay nắm rồi vật mới đi, vật rơi nhanh dần và có chỗ đỡ, đồ chưa ai cầm luôn nằm sau người, đi thì chân phải bước.
- **Chất stop motion**: người và đồ đang cầm diễn 12 hình mỗi giây, máy quay vẫn êm. Thẻ luôn phẳng và nhìn thẳng.
- **Tự bắt lỗi vật lý** (`scripts/physics.py`): vật tự đi, cầm hụt, rơi sai, đè lên người, xuyên tường sàn, lơ lửng, trượt chân. Còn lỗi thì không cho giao. Chỉ áp dụng cho video mới, video cũ dựng lại vẫn như trước.
- Cách làm: `skills/tiktok-edit/references/acting.md` mục 3b. Cảnh mẫu đã thay bằng bản mới.

## Đã có từ 31/12/2026: cách dựng mới
- **Cảnh nối liền có máy quay**: các hình vẽ nằm trong một không gian, máy quay đi êm từ chỗ này sang chỗ khác. Không nghiêng, không rung.
- **Khung mặt linh hoạt**: vòng tròn to, bung kín màn hình ở câu quan trọng; đổi được sang màn hình điện thoại, cửa sổ, khung tranh.
- **Tiếng nhiều lớp**: lệch trái phải theo hình, khung mặt bung hay thu luôn có tiếng.
- **Chọn hướng trước**: Claude gửi 2 hướng kèm hình phác rồi mới vẽ.
- **Tự kiểm tra thêm**: máy quay quá nhanh, chữ bị TikTok che, khung mặt đổi cỡ mà không nghe tiếng thì không cho giao.
- Thêm tiếng riêng của mình (ví dụ gói Sonniss tự tải): `scripts/sfx_import.py`. Kho này không kèm tiếng Sonniss vì giấy phép không cho phát lại; không có thì tự dùng tiếng miễn phí có sẵn.
- **3 giây đầu giữ người xem**: tiêu đề mở đầu rõ ngay từ khung hình đầu tiên, không hiện mờ dần; hình phải đổi ít nhất một lần trước giây thứ 3. Lúc dựng tự đo cả hai, chưa đạt thì báo lỗi.
- **Quy tắc gọn lại**: 63 mục còn 40, chia theo nhóm, bỏ các ý cũ nói ngược ý mới. Cách vẽ ở `references/drawing.md`, giọng ở `references/voice.md`.
- Cách viết: `skills/tiktok-edit/references/edit_styles.md`. Mẫu: `skills/tiktok-edit/kit/assets/motion_templates/_world/example.js`.

## Đã có từ 25/12/2026
- **Vùng an toàn**: có số đo chỗ giao diện TikTok che; cảnh toàn màn hình dời xuống dưới thanh menu; lúc dựng tự báo khi chữ rơi vào chỗ bị che. Xem `skills/tiktok-edit/references/vung_an_toan.md`.
- **Màn hình demo**: một cách làm chung cho mọi demo. Không đóng khung, phần hở lấy đúng màu màn hình đang quay, dải bước nằm ngay dưới.
- **Chốt video**: có thể tự đưa hết lên Google Drive, so khớp từng file, rồi mới xoá file nặng trên máy. Sửa video cũ thì tự lấy về. Tuỳ chọn, chỉ Mac.
- Sửa lại video đã chốt thì bản trước tự chuyển vào `drafts`.
- **Nhân vật diễn tốt hơn**: 5 nét mặt mới (giật mình, hoảng, bực, mệt, cười tít), người đứng cạnh phản ứng trễ hơn một nhịp, vật nặng rơi và nằm yên đúng sức nặng.
- **Tự bắt lỗi tay chân**: tay với hụt, khuỷu chĩa lên, khớp nhảy… còn lỗi thì không cho giao.
- **Tiếng đúng với hành động**: 77 loại (bước chân, giấy, đồ rơi, đóng dấu…), gọi theo tên.
- **Bảng hình rõ hơn**: mỗi cảnh ghi nhân vật đang làm gì và hình thay đổi lúc nào. Cách dùng cả bốn mục: `skills/tiktok-edit/references/acting.md`.

## Đã có từ 24/12/2026
- Art direction vẽ tay cho mọi minh hoạ: mỗi câu một hình riêng, vẽ bằng mẫu `draw`.
- 13 nhân vật mới, đa dạng tuổi, dáng, tóc, da, nghề (xem `skills/tiktok-edit/references/characters.jpg`).
- Không lặp hình giữa các video: có sổ hình đã dùng, lúc dựng báo `LẶP HÌNH` nếu cảnh giống video trước.
- Giọng trong và tự nhiên hơn, tự rút quãng nghỉ; người nói nằm trong dải sát đáy.
- Bản cũ của một video cất vào `drafts`.
- Duyệt bảng hình trước khi dựng: mỗi cảnh một khung hình kèm câu đang nói, duyệt xong Claude mới dựng.
- Tự soát từng chỗ cắt: tiếng bụp, cụt chữ, hình nháy, mặt giật.
- Câu nói nhiều lần thì chấm điểm và gợi ý giữ lần hay nhất.

## Trong kho có gì
- `skills/tiktok-edit`: Skill dựng video, kèm toàn bộ script, mẫu hiệu ứng, font, logo, mô hình tách nền.
- `skills/tiktok-thumbnail`: Skill làm ảnh bìa (khung hình đẹp trong video, câu hook ở khoảng trống trên đầu).
- `skills/hairline-create`, `skills/hairline-adopt`: vẽ hình nét mảnh isometric.
- `install.py`: trình cài cho Mac và Windows. `INSTALL.md`: các bước Claude làm theo.
- `project_template/CLAUDE.md`: luật làm việc của thư mục video.

## Giấy phép phần bên ngoài
- Font Plus Jakarta Sans: SIL Open Font License 1.1 (`LICENSES/OFL-PlusJakartaSans.txt`).
- Font JetBrains Mono (chữ trên thumbnail): SIL Open Font License 1.1 (`OFL.txt` trong `skills/tiktok-edit/kit/assets/brand_kit/fonts_mono`).
- Hairline (Lucas Marques): MIT, file `LICENSE` trong từng Skill.
- Mô hình MediaPipe (BlazeFace, Selfie Multiclass) của Google: Apache 2.0.
- Kho âm thanh `sound-effects` (Barty-Bart/motion-graphics) tải lúc cài, âm thanh CC0, không đóng gói sẵn ở đây.
- Tiếng theo hành động (`skills/tiktok-edit/kit/assets/sfx_action`): từ Freesound, tất cả CC0, nguồn từng file ở `CREDITS.txt` trong thư mục đó.
- Logo và nhận diện JustinAI: chỉ dùng nội bộ cho kênh JustinAI.
