# Codebook gán nhãn thủ công

> **Trạng thái: việc gán nhãn chưa hoàn tất.** Chưa có hệ số Cohen's kappa và chưa có precision của các chỉ báo theo người gán. Tài liệu này mô tả tiêu chí và quy trình, không báo cáo kết quả.

Mục đích của kiểm tra thủ công là đo mức khớp giữa các chỉ báo tự động và phán đoán của người xem bằng chứng công khai: ví, pool và giao dịch. Nhãn thể hiện "dấu hiệu" hoặc "rủi ro", không phải kết luận pháp lý.

Cách mở tệp và thao tác từng bước: [validation/README.md](../validation/README.md) và [validation/HUONG_DAN_KIEM_TAY.md](../validation/HUONG_DAN_KIEM_TAY.md). Khi tài liệu khác nhau, codebook này là nguồn chính về tiêu chí.

## 1. Nguyên tắc

1. **Giá tăng mạnh không phải nhãn.** Nhãn `clear` hoặc `possible` cần ít nhất một bằng chứng hành vi ghi được vào ghi chú.
2. **Không tìm danh tính.** Chỉ xem địa chỉ và giao dịch công khai. Nhãn công khai của explorer cho contract, sàn, router hoặc địa chỉ đốt được dùng để loại trừ giải thích hợp lệ.
3. **Chỉ đọc.** Không giao dịch, không kết nối ví, không gọi hàm contract.
4. **Gán độc lập.** Hai người không xem nhãn của nhau và không bàn từng ca trước khi cả hai xong lượt một và lượt gán lại.
5. **Che kết luận của máy.** Tệp của người gán không có điểm mô hình, kết luận của rule hay lý do ca được chọn. Người đang gán không mở tài liệu kết quả trước khi xong lượt gán lại.
6. **Đúng thời điểm.** Dựa vào thông tin có tại ngày của ca. Diễn biến về sau có thể ghi chú nhưng không được là bằng chứng duy nhất cho một sự kiện sớm hơn.

## 2. Bằng chứng hành vi

Bằng chứng hành vi là một hành động của ví, ghi được bằng địa chỉ kèm ngày hoặc mã giao dịch. Chỉ bốn loại sau được tính:

| Mã | Bằng chứng |
|---|---|
| (a) | Cùng một ví hoặc cụm ví mua rồi bán lượng gần bằng nhau, lặp lại ít nhất 2 lần trong ngày hoặc ở ít nhất 2 ngày |
| (b) | Ít nhất 2 ví giao dịch token nhận khoản ETH hoặc SOL đầu tiên từ cùng một ví |
| (c) | Creator, hoặc ví nhận token trực tiếp từ creator, rút thanh khoản hoặc bán phần lớn lượng nắm giữ |
| (d) | Không quá 3 ví tạo phần lớn volume mua trong ngày giá nhảy |

Các ngưỡng 2 lần, 2 ví và 3 ví là lựa chọn của đồ án, chốt trước khi gán. Chúng **không** lấy từ paper gốc.

**Không tính là bằng chứng hành vi**, chỉ là bối cảnh:

- giá hoặc volume tăng giảm mạnh;
- token LP chưa khoá;
- top-10 holder nắm nhiều;
- ví mới tạo;
- ví chỉ mua một lần và bán một lần, dù hai lượng gần bằng nhau.

## 3. Bốn nhãn

| Mã | Ý nghĩa | Tiêu chí |
|---|---|---|
| `clear` | Dấu hiệu thao túng rõ | Ít nhất hai bằng chứng hành vi độc lập, hoặc một bằng chứng trực tiếp không còn cách giải thích hợp lý khác; **và** đã loại trừ các giải thích ở Mục 5 |
| `possible` | Có khả năng | Có bằng chứng hành vi nhưng chưa loại trừ hết giải thích hợp lệ, hoặc dữ liệu thiếu một phần |
| `legit` | Hợp lệ | Có giải thích hợp lệ rõ ràng, hoặc đã xem được mục then chốt mà không ghi được bằng chứng (a)–(d) nào |
| `unclear` | Không rõ | Không xem được dữ liệu của mục then chốt, ở cả hồ sơ lẫn explorer |

Quy tắc quyết định:

- **`possible` hay `legit`:** ghi được ít nhất một bằng chứng kèm địa chỉ và ngày hoặc mã giao dịch thì chọn `possible`; không ghi được thì chọn `legit`.
- **`clear` hay `possible`:** còn lưỡng lự thì chọn `possible`.
- **`unclear` chỉ dành cho thiếu dữ liệu**, không dành cho trường hợp chưa quyết được. Ghi chú phải nêu lý do. "Quá nhiều giao dịch" không phải lý do: xem năm ví đầu bảng là đủ.
- Ca `unclear` bị loại khỏi mẫu số của precision và được báo riêng.

`legit` có nghĩa là không ghi nhận được bằng chứng theo codebook này. Nó không chứng nhận token an toàn.

Mục then chốt theo loại câu hỏi (số thứ tự ở Mục 4):

| Loại câu hỏi | Mục then chốt |
|---|---|
| `wash_trading`, `lpi`, `pump_dump` | Ví giao dịch trong cửa sổ (3) |
| `rug_pull`, `silent_after_cutoff` | Lịch sử thanh khoản (2) và các giao dịch bán quanh ngày đó |
| `general_review` | Creator (1) và ví giao dịch (3) |

## 4. Checklist trên explorer

Explorer dùng: Etherscan (Ethereum), Basescan (Base), Solscan (Solana). Mỗi ca có một hồ sơ gồm nến quanh sự kiện, tóm tắt ví giao dịch, thanh khoản, holder, creator và link. Hồ sơ chỉ là điểm xuất phát; phần dữ liệu ghi là thiếu phải tự xem trên explorer, không suy diễn.

| # | Việc | Xem gì | Điểm đáng chú ý | Bắt buộc |
|---:|---|---|---|---|
| 1 | Ví creator | Người tạo token, các token khác cùng ví tạo | Tạo hàng loạt token; bán hoặc chuyển phần lớn cung | Mọi ca |
| 2 | Lịch sử thanh khoản | Giao dịch thêm và rút thanh khoản: ai làm, lúc nào | Creator rút ngay trước khi giá sụp | Mọi ca |
| 3 | Ví giao dịch qua lại | 3 đến 5 ví đầu theo volume trong ngày của ca | Mua và bán lượng gần bằng nhau, lặp lại; vài ví chiếm hầu hết volume | Ca wash, LPI, pump and dump, xem tổng thể |
| 4 | Nguồn cấp vốn | Khoản ETH hoặc SOL đầu tiên của ví đáng chú ý | Nhiều ví cùng một nguồn | Nên có |
| 5 | Phân bố holder | Holder lớn, phần của pool, địa chỉ đốt, creator | Top-10 nắm > 30% là mức tham khảo, không phải kết luận | Nên có; bắt buộc với ca xem tổng thể |
| 6 | Tin tức, niêm yết | Thông báo chính thức trong ±3 ngày | Có thông báo thật thì ủng hộ giải thích hợp lệ | Ca giá hoặc volume tăng mạnh, ca xem tổng thể |
| 7 | Bối cảnh thị trường | Biến động ETH hoặc SOL cùng ngày | Cả thị trường cùng giảm | Ca sụp giá |

Lưu ý kỹ thuật:

- Pool Uniswap V4 được định danh bằng mã 66 ký tự và không có trang địa chỉ. Xem qua token và giao dịch.
- Địa chỉ Solana phân biệt chữ hoa và chữ thường.
- Ví ký hoặc ví trả phí có thể là router, bot hoặc ví trung gian, không nhất thiết là người giao dịch cuối.
- Trang holder trên explorer hiển thị trạng thái hiện tại. Số dư tại cutoff lấy từ hồ sơ.

## 5. Giải thích hợp lệ cần loại trừ

| Giải thích | Cách phân biệt |
|---|---|
| Market maker | Mua bán đối xứng đều đặn, biên độ giá hẹp, ví giao dịch nhiều token |
| Bot arbitrage | Mua ở pool này và bán ở pool khác trong cùng giao dịch hoặc khối liền kề |
| Niêm yết, tin tức, lan truyền thật | Có thông báo chính thức, nhiều ví khác nhau |
| Holder phân tán | Top-10 nắm ít, không có cụm cùng nguồn vốn |
| Thanh khoản sâu | Lệnh nhỏ gần như không làm giá nhảy |
| LP đã khoá hoặc đốt | Token LP ở địa chỉ đốt hoặc contract khoá còn hạn |
| Pool mới, volume nhỏ | Volume nền rất thấp làm phần trăm thay đổi lớn |
| Thị trường chung giảm | Các token cùng chuỗi giảm cùng lúc |

## 6. Câu hỏi theo loại ca

Loại câu hỏi cho biết cần kiểm tra điều gì, không gợi ý đáp án.

- **Wash trading.** Các ví mua và bán cân bằng có chuyên giao dịch token này không? Một vài ví có tạo gần hết volume không? Các ví lặp lại có liên hệ chuyển tiền công khai không? Nếu chỉ trùng ví ở nhiều ngày mà chưa rõ liên hệ thì chọn `possible`.
- **LPI.** Giá nhảy do vài lệnh mua trong pool rất mỏng, hay do nhiều ví mua? Thanh khoản có vừa được thêm hoặc rút không?
- **Rug pull.** Creator hoặc ví gắn với creator có rút thanh khoản hoặc bán phần lớn trước hay trong ngày sập không? Sập mà không ghi được bằng chứng hành vi thì chọn `legit` và ghi bối cảnh.
- **Pump and dump.** Ai mua ở đáy và ai bán gần đỉnh? Có cụm ví tích luỹ trước rồi bán ra không, hay chỉ là biến động của token đầu cơ có nhiều ví độc lập?
- **Xem tổng thể.** Làm các mục 1, 2, 3, 5 và 6 trước khi chọn `legit`.
- **Im lặng sau cutoff.** Giao dịch ngừng vì có ví rút thanh khoản hoặc bán lớn, hay token hết người quan tâm? Im lặng tự nó không phải dấu hiệu thao túng.

## 7. Quy trình hai người

| Thành phần | Số ca |
|---|---:|
| Mẫu phân tầng | 73 |
| Ca chung, cả hai cùng gán độc lập | 29 |
| Ca riêng của mỗi người | 22 |
| Tổng mỗi người | 51 |
| Ca mỗi người gán lại | 10 |

Mẫu gồm ca bị gắn cờ, ca gần ngưỡng và ca đối chứng, lấy từ dữ liệu phát triển trước khi mẫu nghiên cứu được mở rộng. Không có ca nào từ tập test.

1. **Chuẩn bị.** Hai người đọc codebook và thống nhất cách hiểu nhãn, không bàn từng ca.
2. **Lượt một.** Mỗi người gán độc lập 51 ca, ghi bằng chứng và các mục checklist đã xem. Tệp không cho biết ca nào là ca chung.
3. **Gán lại.** Sau ít nhất 3 ngày, mỗi người gán lại 10 ca trong tệp mới, không có nhãn cũ. Bước này đo tính nhất quán của từng người.
4. **Kappa.** Tính trên **29 ca chung**, bằng nhãn lượt một.
5. **Thống nhất.** Hai người trao đổi các ca chung bất đồng và ghi nhãn thống nhất vào cột riêng. Nhãn lượt một giữ nguyên.
6. **Nhãn cuối.** Ca riêng lấy nhãn của người được giao. Ca chung lấy nhãn trùng hoặc nhãn thống nhất. Ca không thống nhất được thì không có nhãn cuối và được báo riêng.

Nếu kappa bốn nhãn dưới 0,4, hai người xem lại các ca bất đồng và làm rõ tiêu chí. Nếu việc làm rõ đổi cách hiểu nhãn, các ca bất đồng được gán lại. Kappa của lượt một vẫn được báo cáo. Mẫu và hồ sơ không được sinh lại sau khi bắt đầu gán.

## 8. Cohen's kappa

κ = (p_o − p_e) / (1 − p_e)

- p_o là tỷ lệ ca hai người chọn cùng nhãn.
- p_e là tỷ lệ trùng kỳ vọng nếu mỗi người chọn ngẫu nhiên theo tần suất nhãn của chính mình.

Ví dụ tính tay với hai nhãn và 50 ca: cùng chọn "có" 20 ca, cùng chọn "không" 15 ca, bất đồng 5 và 10 ca. Khi đó p_o = 0,7, p_e = 0,5 và κ = 0,4. Đây là số minh hoạ, không phải kết quả của đồ án.

Công cụ `scripts/compute_kappa.py` tính kappa bốn nhãn và kappa nhị phân (`clear` hoặc `possible` so với `legit`, bỏ `unclear`). Với 29 ca, kappa dao động nhiều nên phải báo kèm số ca.

## 9. Giới hạn đã biết

- **Cỡ mẫu nhỏ.** Nhiều loại sự kiện có rất ít ca, precision có thể không ước lượng được. Không có ngày LPI nào được xác minh, nên không ước lượng được precision cho bước kiểm tra swap của LPI.
- **Ca pump and dump đều là ca đã bị gắn cờ.** Mẫu không có ca âm cho chỉ báo này.
- **Che thông tin không tuyệt đối.** Token lâu đời có thể bị nhận ra qua tên hoặc địa chỉ, và nến trong hồ sơ đủ để người gán tự tính lại ngưỡng sàng lọc.
- **Ca riêng không có người thứ hai kiểm tra.** Chất lượng của chúng chỉ được suy ra từ ca chung và lượt gán lại.
- **Dữ liệu trong hồ sơ có khoảng trống.** Swap chỉ phủ 7 ngày trước cutoff, và hồ sơ Solana không có sự kiện thêm hoặc rút thanh khoản.
- **Không xác nhận dự báo.** Kết quả gán nhãn hỗ trợ diễn giải các ca đã xem, không kiểm chứng dự đoán trên tập test.
