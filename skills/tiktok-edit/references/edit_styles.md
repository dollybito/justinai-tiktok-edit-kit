# Cách dựng Justin đã chốt cho mọi video (31/12/2026)

Đọc file này trước khi vẽ bảng hình cho video mới. Cảnh nối liền, máy quay đi êm, vòng tròn mặt to, tiếng nhiều lớp. **Cách dựng này được dùng lại cho mọi video.**

## 1. Không lặp hình ảnh
Justin chỉ ngại một **hình ảnh, chi tiết** bị dùng đi dùng lại (robot, cửa tiệm, kệ sách…), trong cùng video cũng như giữa các video. Không phải ngại lặp kỹ thuật hay cách dựng: máy quay, vòng tròn mặt, kiểu chuyển cảnh, bộ tiếng cứ dùng lại thoải mái, không cần mỗi video một công thức hay một kỹ thuật mới. Đọc `assets/brand_kit/used_motifs.md` trước khi vẽ, nghĩ hình mới theo nội dung từng câu.

## 2. Gợi ý khi cần ý tưởng (không bắt buộc đổi)
| Thứ | Các cách |
|---|---|
| `story` cách kể | một thế giới liền, máy quay đi giữa các trạm · một căn phòng, đồ vật đổi dần · một bàn làm việc nhìn từ trên xuống · một nhân vật đi suốt câu chuyện · một món đồ biến hình qua từng ý · trước và sau trên cùng một cảnh · bản đồ, đường đi từng chặng · trang sổ tay lật dần · xem sản phẩm thật là chính, hình vẽ chỉ chú thích |
| `face` khung người nói | vòng tròn (đặt giữa, trái hoặc phải) · bung kín màn hình ở câu chốt · trong màn hình điện thoại · trong cửa sổ ứng dụng · khung tranh treo trong cảnh · dải 1/3 sát đáy · mặt kín màn hình là chính, hình vẽ quanh người |
| `open` mở đầu | mặt kín màn hình + tiêu đề lớn · kết quả thật hiện trước, mặt vào sau · đang làm dở một hành động · một con số lớn · một đồ vật rơi vào khung · câu hỏi viết tay |
| `join` chuyển cảnh | đi qua cửa · vật rơi nối hai cảnh · khung mặt bung kín rồi thu lại ở cảnh mới · lật trang · một nét vẽ kéo dài thành cảnh sau · cùng hình dáng (bánh xe thành đồng hồ) · cắt thẳng đúng nhịp nói |
| `sound` bộ tiếng | gỗ và giấy · máy móc, dây cót · văn phòng (phím, dập ghim, máy in) · điện thoại, đồ cổ · nhà bếp · trò chơi, thẻ bài · gần như im lặng, chỉ nhấn 4 đến 5 chỗ |

Demo màn hình thật vẫn theo mục Demo màn hình. Muốn giữ mặt người nói trong lúc xem demo thì chèn clip vào cảnh `world`, vòng tròn mặt ở dưới.

## 3. Đưa 2 hướng trước khi vẽ
Video mới: gửi Justin **2 hướng**, mỗi hướng một hình phác (hai khung chính) và một câu tả: kể thế nào, khung mặt ra sao, chỗ bất ngờ nằm ở đâu. Nói mình nghiêng về hướng nào. Chọn rồi mới làm `board`. Bỏ bước này khi Justin bảo làm luôn: tự chọn hướng hợp nội dung nhất.

## 4. Đoạn cảnh liền `view: "world"`
```json
{"seg":{"1":{"view":"world","world":"workspace/draw/01_ten.js","clips":{"demo":{"file":"workspace/demo/a.mp4","start":0,"at":2.3,"dur":5,"crop":[0,130,1080,840]}}}}}
```
Một đoạn `world` nên dài 10 đến 40 giây, ghép chung được với `screenfull`, `cutout`, `card`. Dòng đầu file là câu chú thích ý tưởng. Mẫu cú pháp đầy đủ là bản 20 giây Justin đã chốt (02/01/2027, có khai vật lý): `assets/motion_templates/_world/example.js` và `example_plan.json` (**xem cách viết, không chép hình**). Dùng đủ bút của `draw` (`HU`, `act`, `Ink`, `ibx`, `itg`, `live`…), thêm:
```js
const A=station(0,0,[-900,200,2200,1300]);            // vẽ vào A; khung bao để ẩn khi ra khỏi hình
camera([[0,0,600,844,1.04],[2.2,1.15,715,926,2.2]]);  // [giây, dài, x, y, phóng]; dài 0 là nhảy, chỉ lúc mặt kín màn hình. drift(1) là độ trôi mặc định
face([[0,0,{full:1}],[1,.6,{x:540,y:1402,r:236,z:1.08}],[9,.6,{phone:1,x:540,y:1340,w:250}],[15,.6,{off:1}]]);  // còn: window{x,y,w,h}, frame{x,y,w,h}
headline([["Không cần",118,0,6.2],["biết code",168,1,6.4]],{from:5.9,to:7.3,line:6.7});   // chữ trên mặt kín màn hình, tự giấu phụ đề
clip("demo",A,{x,y,w,h}); dark(2.5,6.3); capY(1114);
sound(1.4,"scissors","cắt băng",{db:-15,pan:-.3,with:[["impact",-22],["cloth_move",-23,.2]]});
shot(1.9,"Robot cắt băng");                           // khung cho bảng hình
const t0=say_at("thư viện");                          // giây lúc nói cụm đó, "#2" là lần thứ hai
```
- **Máy quay êm** (Justin 31/12/2026: tém lại cho đỡ mỏi mắt, người xem có người lớn tuổi): ít lần đi rõ, nhưng **không đứng im hẳn** (Justin chê bản đứng im là "hơi tém quá"). Mỗi lần đi rõ từ 0,8 giây trở lên, nghỉ ít nhất 1 giây, tổng thời gian đi không quá 36%, không nhanh quá 2600 px mỗi giây, phóng không quá 2,2 lần, mặt bung kín không quá 3 lần mỗi phút. Bản Justin chốt: 4 lần đi rõ trong 20 giây, khoảng 20% thời gian. Lúc nghỉ: trôi rất nhẹ (`drift(1)`, tự có), thêm một hai lần đẩy chậm 5 đến 10% trong 2 đến 3 giây. **Không nghiêng** (Justin xem bản nghiêng 1 độ rồi bảo bỏ), không rung. Vẫn phải sáng tạo như bản đầu (đi qua cửa, vật rơi nối cảnh), chỉ là không bay quá. `build` tự đo, vượt là LỖI.
- Lúc máy quay nghỉ thì **trong cảnh** vẫn có việc đang xảy ra.
- Trạm đặt sao cho chữ và mặt nhân vật nằm trong y 270 đến 1100 trên màn hình; vòng tròn mặt bán kính khoảng 236 (Justin chê 186 là hơi nhỏ), tâm y khoảng 1402 để cằm nằm trên y 1584 (phần mô tả của TikTok), phụ đề y 1114, đáy cảnh không quá y 1055.
- Khung mặt phải thu xong trước khi phụ đề kế tiếp hiện, không thì chữ đè lên mặt.
- Người 12 hình mỗi giây, máy quay 30. Vật được cầm, rơi thì khai `prop`, `solid`, `rest` (`acting.md` mục 3b).
- Xem nhanh: `scripts/world.py` soát máy quay, tay chân, vật lý, chữ. `board` lấy khung theo `shot`.

## 5. Tiếng nhiều lớp
**Chuyển động lớn nào cũng phải có tiếng** (Justin 31/12/2026: khung mặt bung ra mà không nghe gì, "thiếu hơn bản đầu"): `expand` khung mặt bung kín, `shrink` thu lại, `glide` máy quay lướt sang cảnh khác, `fall` vật rơi. Giây ghi là lúc tiếng **to nhất**, đặt vào giữa chuyển động. `expand`, `shrink` quên đặt thì máy tự thêm, `build` đo xem có nghe được trên loa điện thoại không (chỉ tính âm trên 250 Hz). Món nào bật ra, rơi xuống, đặt vào cũng có một tiếng nhỏ. Đổi kho tiếng hay sửa cách phối thì so với bản Justin đã khen: phần hiệu ứng không được nhỏ đi hay mất lớp nào.
Không rải đều. Mỗi 20 giây khoảng 15 đến 20 thời điểm (bản Justin chốt có 19), chỗ quan trọng có 2 đến 4 lớp (`with`: loại, mức dB, lệch giây), đặt trái phải theo vị trí hình (`pan` -1 đến 1, `pan2` là nơi dừng). Trước câu chốt để hở một nhịp. Xem loại tiếng bằng `scripts/sfx.py`; `[kho riêng]` là tiếng Sonniss.
**Kho `assets/sfx_pro`**: giấy phép cho dùng trong video, **cấm phát lại file tiếng**: không chép vào Skill, bộ công cụ, GitHub. Máy khác không có kho này thì vẫn chạy bằng tiếng CC0. Loại chỉ có trong kho riêng thì máy khác tự dùng tiếng CC0 gần nhất (`ALT` trong `scripts/sfx.py`). Thêm tiếng lẻ: `scripts/sfx_import.py add <file> <loại> [từ] [tới]`.
