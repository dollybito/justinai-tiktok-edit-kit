# Diễn xuất, sức nặng, tiếng theo hành động (Justin duyệt 5 mục ngày 25/12/2026)

Đọc file này trước khi vẽ cảnh có người hoặc có đồ vật rơi, kéo, ném. Mọi hàm dùng được ngay trong file `draw`, cần `"ink": true`.

## 1. Nghĩ hành động trước, hình sau
Mỗi cảnh trả lời ba câu rồi mới vẽ: ai đang **làm gì** (động từ), **cái gì gây ra** việc đó, người khác **phản ứng** ra sao. Ghi vào overlay để hiện trên bảng hình:
```json
{"template":"draw", "doing":"Khoa nghe nhạc, tạ rơi trước mặt, Khoa giật lùi",
 "beats":[[1.0,"Mai ôm giấy đi vào"],["bất cứ lúc nào","dây đứt, tạ rơi"],[3.1,"giấy bay"]], "vars":{...}}
```
`beats`: điều thay đổi trên hình, mốc là giây trong cảnh hoặc cụm từ trong lời. Quá 3 giây không có gì đổi thì `board` báo THIẾU. Đây là thay đổi **bên trong** cảnh, không phải cắt cảnh: nhịp đổi cảnh vẫn 5 đến 8 giây.

## 2. Nét mặt: `face` trong tư thế của `act()` (xem `faces.jpg`)
`shock` giật mình · `panic` hoảng, đổ mồ hôi · `mad` bực, gắng sức · `tired` mệt, chán · `joy` cười tít · bỏ trống: mặt thường (`sm`, `op`, `eb`).
- Đổi mặt đúng từ đang nói, giữ ít nhất 0,6 giây. Tư thế nào không ghi `face` thì về mặt thường.
- `mad`, `tired` có `op` trên .22 thì mở miệng. `say(t,q,[[từ,tới],…])` trong `pre` để mấp máy miệng đúng lúc nói.
- `react(t,q,giây,{face,dir,late,hold})` trong `pre`: giật mình nhanh gọn. Người chính `late` .1, người đứng cạnh `late` .3 đến .4.

## 3. Sức nặng
| Hàm | Dùng khi |
|---|---|
| `F=fall(y0,y1,{t0 hoặc land,kind})` | vật rơi. `heavy` tạ, két (gần như không nảy); `mid` sách, hộp; `light` bút, ly giấy. `F(t)` là y, `F.land` là lúc chạm đất |
| `dust(p,x,y,F.land,{k,w})` | bụi tung hai bên khi vật nặng chạm đất, `w` là nửa bề ngang vật |
| `flutter(t,{t0,dur,x,y0,y1,A})` | tờ giấy chao xuống, trả về `{x,y,r}` |
| `heavy(t,a,d,{late})` | kéo, đẩy vật nặng: nhúc nhích trễ, dừng trễ. Nhân với quãng đường |
| `swing(t,a,A)` | dây, biển treo còn đung đưa sau khi chỗ treo đã dừng |
- Vật nặng chạm đất thì người gần đó nhún: `q.hy+=dip(t,F.land,9)`.
- Vật nảy vì sức nặng là đúng; **thẻ, khung, tiêu đề vẫn không nảy, không vượt đích**.
- Đẩy, cầm vật thì khoá tay `q.Lk`, `q.Rk` vào vật, chỉ bật khi người đã cúi tới nơi.
- Bước lùi, bước tới: nhấc chân (`fl` có y âm giữa bước), không kéo lê.

## 3b. Vật lý đúng (Justin chốt 02/01/2027)
Justin chê bản cũ "phi vật lý": người trượt thang đi qua mà nằm sau món đồ lát nữa mới lấy. Năm điều phải giữ:
- **Trước sau**: đồ chưa ai cầm luôn vẽ sau người, chỉ ra trước khi đã nằm trong tay. Thứ tự vẽ: kệ, đồ trên kệ, thang, người.
- **Có lực mới có chuyển động**: tay chạm, nắm, rồi vật mới đi theo tay. Tính đường đi của **vật** trước, rồi khoá tay (`q.Lk`, `q.Rk`) vào mép vật, đừng làm ngược lại.
- **Rơi và đỡ**: vật rơi nhanh dần đều (`fall`, hoặc y = y0 + v0·t + 1650·t²), ngang thì đều; chạm là dừng, chỗ bị chạm lún nhẹ. Không xuyên tường, xuyên sàn. Nằm yên thì phải có chỗ đỡ.
- **Di chuyển**: có bước chân hoặc có bánh xe. Robot, con vật cũng phải nhấc chân.
- **Nhịp**: lấy đà, làm, dừng êm; xong việc này mới tới việc kia. Máy quay đi theo hành động.

**Nhịp hình**: người, vật đang cầm, thang hay xe người đang đứng trên đều chạy **12 hình mỗi giây** (`qz(t)`), ra chất scrapbook, stop motion. Justin xem bản người chạy 30 hình và chê "smooth quá". Máy quay, chữ, vật đang bay, thẻ bật lên thì đủ 30. Vật cầm trên tay phải cùng nhịp với người: tính theo `qz(t)` lúc còn trong tay, `t` sau khi buông.
**Thẻ, artifact luôn phẳng, nhìn thẳng** khi bưng, đặt, bật lên: không nghiêng, không ép bẹp, không `skewX`. Thẻ đứng trên trang giấy, mặt bàn thì có hai chân cột. Chỉ lúc bị tung lên không mới được xoay.

**Khai để máy soát** (`scripts/physics.py`, chạy sẵn trong `sketch`, `board`, `build`; còn LỖI thì `deliver` từ chối). Plan của video mới có sẵn `"physics": true`; video cũ không có thì không bị soát.
```js
prop(the.box,"thẻ",{size:[71,69],hold:[[2,4,h,"l"]],fly:[[4,4.6]]});   // trong tay h (tay trái) giây 2 đến 4, bay tới 4.6; ngoài ra phải nằm yên
prop(ta.box,"tạ",{size:[60,50],fall:F});                              // F=fall(...)
solid(S,"sàn",[-400,1240,1500,1640]); rest(S,"mặt kệ",[84,940,996,972]);  // không được xuyên qua ; chỗ đặt được đồ
fixed("tay quay"); walker("robot",t=>[[x,cao],[x,cao]]);               // vật gắn chặt ; hai bàn chân của nhân vật không dùng HU
```
Cách khai đầy đủ nằm cuối `assets/motion_templates/draw/ink.js`. Máy bắt: vật tự đi, tay cầm hụt, nhảy chỗ, rơi sai, đè lên người, xuyên tường sàn, lơ lửng, trượt chân, khựng. Cảnh có cầm nắm mà quên khai cũng là LỖI.

## 4. Tiếng đúng hành động
`cue(t,"tên loại","mô tả")` đặt đúng khung hình chạm. Xem đủ 77 loại: `.venv/bin/python scripts/sfx.py`. Hay dùng: `heavy_drop` tạ, két · `book_drop` sách · `hit_small` vật nhỏ · `paper_slide`, `paper_rustle`, `paper_tear`, `card_deal` giấy · `stamp` · `latch` · `lever` · `ratchet` vặn núm · `door_slam` · `rope_creak`, `rope_snap` · `coins` · `body_drag` kéo lê · `crowd_gasp`.
- Tiếng bước chân tự đặt: `steps(t=>M(t),từ,tới,"step_wood")`, `M(t)` là kết quả `walk` hoặc `stride`. Bước chân rất nhỏ nên không tính vào mức 1 tiếng mỗi giây.
- Có tiếng thật cho việc đó thì dùng tiếng thật, không dùng `appear` hay `movement`. Chữ, thẻ hiện thì vẫn dùng loại cũ.
- Hai tiếng cách nhau dưới 0,12 giây thì tiếng yếu hơn tự bị bỏ: dời ra nếu cần cả hai.
- Tất cả là CC0, nguồn từng file ở `assets/sfx_action/CREDITS.txt`. Thêm file mới thì mở trang gốc xem đúng CC0 mới lấy. Không thêm tiếng căng thẳng kéo dài hay nhạc.

## 5. Tự bắt lỗi tay chân
`.venv/bin/python scripts/joints.py [số thẻ]`, hoặc `--file <cảnh.js> --dur <giây>`. Chạy sẵn trong `sketch.py`, `board`, `build`; còn LỖI thì `deliver` từ chối.
- **LỖI**: tay với hụt vật đang cầm, chân với hụt, khuỷu chĩa lên, khuỷu lật bên, khớp nhảy.
- **Xem lại** (nhìn bằng mắt rồi quyết): chân trượt, điểm đặt tay xa hơn cánh tay, tay che mặt.
- Sửa: tay với hụt thì cho người đứng gần hơn, `lean` nhiều hơn hoặc hạ `hy`. Khuỷu lật thì thêm một tư thế ở giữa, hoặc đưa cả hai tay ra trước thân. Khuỷu chĩa lên thì đổi `b` (1 hoặc -1) hoặc hạ cổ tay.
- Bộ này không thay cho mắt: vẫn xem dải khung cách nhau 0,1 giây ở chỗ động tác nhanh.
