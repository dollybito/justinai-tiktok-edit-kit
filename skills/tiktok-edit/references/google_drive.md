# Lưu trên Google Drive (tuỳ chọn, chỉ trên Mac)

Chưa nối Drive thì `close` chỉ cất video vào `output_final/` trên máy, không xoá gì. Đã nối thì mỗi lần chốt, mọi thứ của video lên Drive, máy chỉ giữ phần nhẹ.

## Nối lần đầu (chỉ khi người dùng nhờ)
1. Người dùng cài app Google Drive cho máy tính và tự đăng nhập. Claude không nhập mật khẩu hộ.
2. Người dùng tạo một thư mục cho video trên Drive của mình rồi gửi link. Chạy `.venv/bin/python scripts/archive.py drive-set "<link>" "<đường dẫn của nó trong My Drive>"`.
3. Lần chốt đầu tiên: `drive-done` chỉ đưa lên và so khớp, **chưa xoá gì**. In danh sách bằng `drive-free`, gửi người dùng xem, nói rõ sau khi xoá thì Drive là bản duy nhất. Người dùng đồng ý cho tự xoá mới chạy `drive-auto on`. Không đồng ý thì để `off`: vẫn lưu lên Drive, máy giữ nguyên.

## Mỗi lần
1. Người dùng nói chốt: `tiktok.py close "<tên>"`, rồi chạy nền `caffeinate -i .venv/bin/python scripts/archive.py drive-done`. Lệnh chép qua app Google Drive, chờ lên xong, bỏ bản tạm rồi tải ngược từ Drive về so từng byte. Khớp hết và `drive-auto` đang bật thì mới xoá trên máy `originals/` và video `.mp4` của video đó. Thiếu hay lệch một file thì giữ nguyên cả video, in `GIỮ LẠI`.
2. Máy luôn giữ: thumbnail, `du_an.zip`, `noi-dung.txt`, `DANH_SACH.csv`, `.drive.json` (sổ mã và dấu từng file). Đừng xoá, mất sổ là không tự lấy về được.
3. Người dùng nói sửa video X: `tiktok.py find`, rồi `tiktok.py reopen <tên>`: tự lấy video gốc của riêng video đó về, so từng file. Chốt lại thì video gốc không phải tải lên lần nữa; bản trước tự chuyển sang `drafts` ở cả máy và Drive. Chỉ xem lại video thành phẩm: `archive.py drive-fetch <tên> --video`.
4. Báo một dòng: video nào đã lên, đã xoá bao nhiêu GB trên máy.

Không xoá gì trên Drive, kể cả bản cũ. Video gốc trùng hệt giữa các video chỉ có một bản trên Drive, sổ ghi `same_as`. Không đổi quyền chia sẻ.

## Gặp dòng báo
- `TẠO THƯ MỤC THÁNG: 01/2027 | cha: <mã>`: có kết nối Google Drive của Claude thì dùng `search_files` (`parentId = '<mã>'`) xem đã có thư mục tên đó chưa; chưa có thì `create_file` với `title` đúng tên có dấu `/`, `contentMimeType` `application/vnd.google-apps.folder`, `parentId` là mã cha. Không có kết nối thì nhờ người dùng tạo thư mục trên web rồi gửi link, mã là phần sau `folders/`. Rồi `archive.py drive-month 2027-01 <mã>` và chạy lại.
- `CHƯA XONG`: chạy lại `drive-done`, nó làm tiếp chỗ dở. Trùng tên với file khác: báo người dùng, không đè.
- `máy không đủ chỗ`: báo người dùng, đừng tự xoá thứ khác.
- `KHÔNG THẤY` hoặc `không phản hồi`: nhờ người dùng mở app Google Drive, kiểm tra đã đăng nhập, rồi dừng.
