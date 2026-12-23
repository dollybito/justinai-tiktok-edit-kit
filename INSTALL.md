# Hướng dẫn cài (dành cho Claude)

Người dùng đưa bạn link kho này và nhờ cài. Họ có thể không biết code: **tự chạy hết các lệnh**, trả lời tiếng Việt, ngắn, không thuật ngữ. Chỉ nhờ họ làm khi máy hỏi mật khẩu hoặc xin quyền.

Bộ này gồm: Skill `tiktok-edit` (dựng video), `tiktok-thumbnail` (ảnh bìa), `hairline-create`, `hairline-adopt` (hình nét mảnh), thương hiệu JustinAI (màu, font Plus Jakarta Sans, logo), và một thư mục làm việc. Lần đầu tải khoảng 3 GB (Python, FFmpeg, trình duyệt dựng hiệu ứng, mô hình nghe giọng), mất 10 đến 30 phút tuỳ mạng.

## 1. Lấy kho về
Chọn chỗ tạm, ví dụ thư mục Downloads:
```bash
git clone <link kho> justinai-tiktok-edit-kit
```
Kho riêng tư mà báo không có quyền: nhờ người dùng đăng nhập GitHub (`gh auth login`) bằng tài khoản đã được mời vào kho, rồi thử lại. Không có `git` thì tải file ZIP từ GitHub (nút Code, Download ZIP) và giải nén.

## 2. Cài `uv` (trình cài Python), nếu máy chưa có
Kiểm tra: `uv --version`. Chưa có thì:
- **Mac**: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Windows** (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

Cài xong mà lệnh `uv` chưa nhận, dùng đường dẫn đầy đủ: Mac `~/.local/bin/uv`, Windows `%USERPROFILE%\.local\bin\uv.exe`.

## 3. Chạy trình cài
Hỏi người dùng muốn đặt thư mục làm việc ở đâu. Mặc định là `~/Claude Code/Video Editor` (Windows: `C:\Users\<tên>\Claude Code\Video Editor`). Đường dẫn không nên có dấu tiếng Việt.
```bash
cd justinai-tiktok-edit-kit
uv run --python 3.12 install.py "<thư mục làm việc>"
```
Lệnh chạy lâu (tới 30 phút): chạy nền hoặc đặt thời gian chờ dài, đừng ngắt giữa chừng. Chạy lại cũng không sao, phần đã có được giữ.

Trình cài tự làm:
1. Chép 4 Skill vào `~/.claude/skills/` (bản cũ cùng tên cất vào `~/.claude/skills/_backup/`).
2. Dựng thư mục làm việc: `input_raw/`, `output_final/`, `assets/` (font, logo, mẫu hiệu ứng, mẫu thumbnail), `scripts/`, `CLAUDE.md`.
3. Python 3.12 riêng cho dự án (`.venv`) và thư viện, trình duyệt Chromium để dựng hiệu ứng.
4. FFmpeg riêng trong `.tools/` (Mac: conda-forge; Windows: bản BtbN), có bộ vẽ phụ đề.
5. Mac có Xcode Command Line Tools thì dựng thêm bộ tách nền và bớt vang giọng của Apple. Không có thì dùng bộ tách nền của Google, vẫn chạy được.
6. Tải Skill `sound-effects` (kho âm thanh CC0, không nhạc nền) từ GitHub Barty-Bart/motion-graphics. Có Node.js thì cài thêm Hyperframes; không có thì dùng Playwright, kết quả như nhau.
7. Kiểm tra: dựng thử một hiệu ứng. Dòng cuối in **XONG** là đạt; **CHƯA XONG** thì đọc lý do, sửa rồi chạy lại.

## 4. Báo cho người dùng
Khi đã XONG, nói ngắn gọn:
- Mở thư mục làm việc trong Claude Code (Code tab của app Claude, hoặc `claude` trong thư mục đó).
- Thả video quay mặt (và hình, clip nếu có vào `input_raw/source/`) vào `input_raw/`, rồi nói: **"edit video TikTok"**.
- Góp ý theo giây, ví dụ "giây 12 đổi chữ…", Claude sửa và giao lại. Nói **"chốt video này"** để cất vào thư mục tháng trong `output_final/`.

## Lỗi hay gặp
- **Windows báo thiếu quyền chạy script PowerShell**: dùng đúng lệnh ở bước 2 (có `-ExecutionPolicy ByPass`).
- **Mạng chặn tải mô hình** (Hugging Face, GitHub): thử lại hoặc đổi mạng; trình cài chạy lại được.
- **Mac Intel hoặc Windows**: video tiếng Anh dùng Whisper thay cho Parakeet (chậm hơn một chút).
- **Windows**: trong Skill, mọi lệnh `.venv/bin/python` đổi thành `.venv/Scripts/python.exe`. File `CLAUDE.md` của thư mục làm việc đã nhắc điều này.
- Kiểm tra lại bất cứ lúc nào: `uv run --python 3.12 install.py "<thư mục làm việc>" --check`.

## Cập nhật bản mới
Ai tải kho về trước 24/12/2026 thì thư mục trên máy còn tên cũ `justinai-tiktok-kit`: vào thư mục đó chạy như dưới, GitHub tự chuyển sang tên mới.
```bash
cd justinai-tiktok-edit-kit && git pull
uv run --python 3.12 install.py "<thư mục làm việc>"
```
Video trong `input_raw/`, `output_final/` và mẫu đã học riêng không bị đụng tới. Quy tắc đã học riêng trên máy nằm trong Skill: bản cũ được cất ở `~/.claude/skills/_backup/`, nếu cần thì chép phần "Quy tắc đã học" từ đó sang.
