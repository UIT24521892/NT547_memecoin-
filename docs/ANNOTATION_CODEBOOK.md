# Codebook gán nhãn thủ công (manual validation)

> Bản nháp tạo 2026-12-03 [claude]; cập nhật cùng ngày theo quyết định của sinh viên: **chia đôi + ca chung, mẫu 73 ca (mở rộng từ 65 cùng ngày, trước khi ai gán), có hồ sơ bằng chứng** (Mục 6, 10); nhóm 2 người duyệt và có thể sửa tiêu chí **trước khi** bắt đầu gán (nếu sửa sau khi đã gán thì phải gán lại, vì kappa mất ý nghĩa). Công cụ này **không** gán nhãn thay nhóm. Lịch: PLAN Mục 8 ghi 10–17/12; nhóm bắt đầu sớm 07/12.

Mục đích: đo **precision thực tế** của từng indicator và của detector, và xem detector bỏ sót hay nhầm token nào. Nhãn ở đây là phán đoán của người xem **bằng chứng hành vi công khai** (ví, pool, giao dịch). Đây là "dấu hiệu / rủi ro", không phải kết luận pháp lý.

## 1. Nguyên tắc (đọc trước khi gán)

1. **Giá tăng mạnh không phải nhãn.** Giá +300% chỉ là bối cảnh. Một ca chỉ được gán "manipulation rõ" hoặc "có khả năng" khi có **ít nhất một bằng chứng hành vi** ghi được vào cột `note_annotatorN` của mình (ví nào, giao dịch nào, pool nào).
2. **Không doxxing.** Chỉ xem địa chỉ ví và giao dịch công khai. Không tìm tên, mạng xã hội cá nhân hay danh tính ngoài đời của chủ ví; không ghi các thông tin đó vào ghi chú. Nhãn tin tức/niêm yết chỉ dựa trên thông báo chính thức của dự án hoặc sàn. Được dùng nhãn công khai của explorer cho contract, sàn, router, địa chỉ burn để loại trừ giải thích hợp lệ; không tra cứu hay ghi danh tính cá nhân.
3. **Chỉ đọc.** Không giao dịch, không kết nối ví, không gọi hàm contract. Explorer chỉ để xem.
4. **Gán độc lập.** Mỗi người điền cột của mình (`label_annotatorN`, `note_annotatorN`), không xem cột của người kia, không bàn về từng ca trước khi cả hai xong lượt 1.
5. **Ngôn ngữ:** dùng "dấu hiệu", "rủi ro", "nhất quán với thao túng". Không viết "lừa đảo" khi chưa có bằng chứng hành vi.
6. **Mù về kết luận của rule và model:** người gán chỉ dùng file của mình (`validation/blind_annotator1.csv` hoặc `blind_annotator2.csv`: không có tầng, loại sự kiện, nhóm, việc rule đã xác nhận hay bác, điểm model; cột `question` chỉ nói loại câu hỏi; `facts` chỉ là số liệu trung tính) và **hồ sơ bằng chứng** `validation/dossiers/<sample_id>.md` (cột `dossier` trong file mù; cũng trung lập). Bản đầy đủ `sample.csv` chỉ dùng khi phân tích: người gán không mở. Gán theo bằng chứng, không theo cảm giác "rule/model đã nói gì".
7. Gán nhãn theo **thông tin có thể thấy tại thời điểm của ca** (ngày sự kiện/cutoff) càng nhiều càng tốt; chuyện xảy ra sau đó (token sập, creator bị cộng đồng tố) có thể ghi vào `note` nhưng không được là bằng chứng duy nhất cho nhãn của một sự kiện sớm hơn.

## 2. Bốn nhãn

### 2.0 Bằng chứng hành vi là gì (nhóm chốt 03/12, trước khi gán)

**Bằng chứng hành vi** là một *hành động* của ví, ghi được bằng **địa chỉ + ngày hoặc tx**. Chỉ 4 loại sau được tính:

- **(a)** Cùng một ví (hoặc cụm ví) mua rồi bán lượng gần bằng nhau, lặp lại **≥ 2 lần** trong ngày hoặc ở **≥ 2 ngày**.
- **(b)** **≥ 2 ví** giao dịch token này nhận vốn (ETH/SOL) đầu tiên từ **cùng một ví**.
- **(c)** Creator, hoặc ví nhận token trực tiếp từ creator, **rút thanh khoản** hoặc **bán phần lớn** lượng nắm giữ.
- **(d)** **≤ 3 ví** tạo phần lớn volume mua trong ngày giá nhảy.

**Không tính là bằng chứng hành vi** (chỉ là bối cảnh hoặc trạng thái rủi ro; ghi vào note được, nhưng không đủ để gán `possible`): giá hoặc volume tăng/giảm mạnh; LP chưa khoá; top-10 nắm nhiều; ví mới tạo; cột "cân bằng mua/bán" cao ở ví chỉ mua 1 lần và bán 1 lần.

**Quy tắc chọn giữa `possible` và `legit`:** ghi được ít nhất một bằng chứng (a)–(d) kèm địa chỉ + ngày/tx thì gán `possible` (hoặc `clear` nếu đạt Mục 2.1); không ghi được thì gán `legit`.

Các ngưỡng "≥ 2 lần", "≥ 2 ví", "≤ 3 ví" do reviewer đề xuất và nhóm chốt ngày 03/12; chúng **không** lấy từ paper. Báo cáo phải ghi rõ điều này.

Mã trong CSV: `clear`, `possible`, `legit`, `unclear` (sửa 03/12 theo review: chỉ dùng 4 mã tiếng Anh viết thường này, không dùng tên tiếng Việt).

### 2.1 `clear` — manipulation rõ

- **Như trẻ 5 tuổi:** thấy tận mắt hai bạn trong lớp đưa qua đưa lại cùng một cái kẹo để giả vờ lớp mình có nhiều giao dịch.
- **Tiêu chí:** có **ít nhất hai** bằng chứng hành vi độc lập, hoặc một bằng chứng trực tiếp không còn cách giải thích hợp lý nào khác, và **đã loại trừ** các giải thích ở Mục 4. Ví dụ: cùng một ví (hoặc cụm ví cùng nguồn cấp vốn) mua rồi bán lượng gần bằng nhau liên tục trong ngày; creator rút gần hết thanh khoản rồi giá giảm > 99%; vài ví mua gần hết khối lượng và giá nhảy trong pool rất mỏng.
- **Ví dụ đời thường:** quán chỉ có 1 khách, nhưng camera cho thấy chủ quán nhờ 3 người quen lần lượt mua đi bán lại cùng một món để giả vờ đông khách.

### 2.2 `possible` — có khả năng

- **Như trẻ 5 tuổi:** thấy chuyện lạ và có một manh mối, nhưng chưa chắc.
- **Tiêu chí:** có **một** bằng chứng hành vi đáng ngờ và **chưa** loại trừ hết giải thích hợp lệ (hoặc dữ liệu thiếu một phần). Ví dụ: vài ví lặp lại ở nhiều ngày nhưng có thể là bot arbitrage/market maker; LP thêm bởi creator và rút một phần nhưng chưa rõ mục đích.
- **Ví dụ đời thường:** một khách ngày nào cũng mua và trả lại đúng món đó; có thể là người đổi ý liên tục, cũng có thể là tạo doanh thu giả.

### 2.3 `legit` — hợp lệ

- **Như trẻ 5 tuổi:** nhìn kỹ rồi, đông khách vì khách thật đến mua.
- **Tiêu chí:** đã kiểm tra checklist (Mục 3) và thấy **giải thích hợp lệ rõ ràng** cho dấu hiệu của rule, **hoặc** đã xem được mục then chốt (Mục 2.4) mà không ghi được bằng chứng hành vi (a)–(d) nào (Mục 2.0). Ví dụ: volume tăng vì niêm yết CEX hoặc tin tức thật, nhiều ví khác nhau mua bán độc lập, thanh khoản sâu và LP đã khoá.
- **Ví dụ đời thường:** quán đông đột xuất vì được báo địa phương khen, khách khác nhau, ai cũng trả tiền thật.

### 2.4 `unclear` — không rõ

- **Như trẻ 5 tuổi:** chưa nhìn thấy đủ để biết.
- **Tiêu chí (nhóm chốt 03/12):** chỉ gán `unclear` khi **không xem được dữ liệu cho mục then chốt** của câu hỏi, ở **cả** hồ sơ lẫn explorer. Mục then chốt theo loại câu hỏi:
  - `rug_pull`, `silent_after_cutoff`: lịch sử thanh khoản (#2) và các giao dịch bán quanh ngày đó;
  - `wash_trading`, `lpi`, `pump_dump`: ví giao dịch trong cửa sổ (#3);
  - `general_review`: creator (#1) và ví giao dịch (#3).
- **Xem được mà không thấy bằng chứng hành vi thì gán `legit`, không phải `unclear`.**
- "Quá nhiều giao dịch" **không** phải lý do `unclear`: với #3, mở **5 ví đầu** bảng Top 10 ví của hồ sơ là đủ.
- Mục bắt buộc khác (không phải mục then chốt) không xem được sau khoảng 5 phút: ghi "#N không xem được (lý do)" vào note rồi gán theo các mục còn lại.
- Không dùng `unclear` cho trường hợp "lưỡng lự giữa clear và possible": chọn `possible`. Ghi rõ **vì sao** không rõ vào `note`. Ca `unclear` bị loại khỏi mẫu số precision và được báo cáo riêng.
- **Ví dụ đời thường:** camera quán hỏng đúng giờ đó; không thể nói gì.

## 3. Checklist kiểm tra trên explorer

**Mỗi ca có hồ sơ** `validation/dossiers/<sample_id>.md` gom sẵn: nến ngày/giờ quanh sự kiện, tóm tắt ví giao dịch trong cửa sổ (top ví theo volume, lệnh mua/bán, mua − bán, độ cân bằng mua/bán, số ví duy nhất, tỷ lệ mua), thanh khoản, holder, creator, link explorer, và mục "Dữ liệu không có" (đừng suy diễn phần thiếu: tự xem explorer). Hồ sơ chỉ là điểm xuất phát để mỗi ca tốn khoảng 15–20 phút (ước lượng, xem Mục 6); **không phải bằng chứng đã đủ**: các mục bắt buộc của bảng dưới vẫn phải xem trên explorer, và ghi vào `note` mục nào đã xem.

Explorer: Etherscan (Ethereum), Basescan (Base), Solscan (Solana). Link token, pool và 1–3 giao dịch minh hoạ có sẵn trong cột `links` (3 giao dịch là các swap lớn nhất trong cửa sổ của ca, lấy từ dữ liệu đã thu; chỉ để bắt đầu, không phải bằng chứng đại diện). Pool Uniswap V4 là mã 66 ký tự, **không có trang địa chỉ**: xem qua token và giao dịch. Không có link giao dịch thì ca đó nằm ngoài cửa sổ swap đã thu: dùng trang token/pool trên explorer.

Ghi vào `note` ngắn gọn: mục nào đã xem, thấy gì.

| # | Việc | Xem gì | Dấu hiệu đáng chú ý | Bắt buộc |
|---|---|---|---|---|
| 1 | **Ví creator / deployer** | Trang token → người tạo; các token khác cùng ví tạo | Tạo hàng loạt token; token trước đó đã sụp; creator giữ/bán phần lớn supply | Có |
| 2 | **Lịch sử thêm/rút thanh khoản** | Giao dịch `Mint`/`Burn`/add/remove liquidity của pool; ai thực hiện, lúc nào | Creator rút LP ngay trước khi giá sụp; LP không khoá/burn; thêm thanh khoản rất nhỏ | Có |
| 3 | **Ví giao dịch qua lại** | Trong ngày của ca: ví nào mua và bán lượng gần bằng nhau, lặp lại nhiều ngày | Vài ví chiếm hầu hết volume; mua và bán cùng khối lượng trong cùng ngày; trình tự đều đặn | Có (ca wash/LPI/pump_dump) |
| 4 | **Nguồn cấp vốn (công khai)** | Ví đáng ngờ nhận gas/ETH/SOL đầu tiên từ đâu; có cùng nguồn không | Nhiều ví giao dịch được cấp vốn từ cùng một ví | Nên có |
| 5 | **Phân bố holder** | Top holder; phần của pool, burn, creator, ví mới | Top-10 nắm > 30% supply (ngưỡng tham khảo của paper, không phải kết luận) | Nên có |
| 6 | **Tin tức / niêm yết** | Thông báo chính thức của dự án hoặc sàn trong ±3 ngày của sự kiện | Niêm yết CEX, thông báo hợp tác thật → giải thích hợp lệ | Có (ca giá/volume tăng mạnh) |
| 7 | **Bối cảnh thị trường** | Cùng ngày các token cùng chuỗi có biến động tương tự không | Cả thị trường cùng giảm → giảm giá không đặc thù | Khi ca là rug/sụp giá |

Ghi chú theo chuỗi: Solana phân biệt hoa thường trong địa chỉ (không đổi chữ). Ví trả phí không phải lúc nào cũng là người giao dịch (aggregator, bot, ví trung gian): đọc số dư trước/sau của giao dịch trên Solscan khi nghi ngờ. EVM: ví gọi giao dịch có thể là router; xem ví nhận token.

## 4. Giải thích hợp lệ cần loại trừ trước khi gán `clear`/`possible`

| Giải thích | Cách phân biệt |
|---|---|
| **Market maker / bot thanh khoản** | Mua bán đối xứng đều đặn, biên độ giá hẹp, nhiều ngày; ví có lịch sử giao dịch rộng nhiều token. Có thể giống zero-risk nhưng không bơm giá và không rút LP → thường `possible` hoặc `legit` tuỳ bằng chứng. |
| **Bot arbitrage** | Giao dịch cùng giao dịch/khối giữa hai pool (mua pool này, bán pool kia). Nhìn thấy trong cùng một tx hoặc khối liên tiếp. |
| **Niêm yết CEX / tin tức / viral thật** | Có thông báo chính thức, nhiều ví khác nhau, volume giảm dần sau đó. |
| **Holder phân tán** | Top-10 nắm ít, hàng nghìn holder độc lập, không có cụm cùng nguồn vốn. |
| **Thanh khoản sâu** | Lệnh mua nhỏ gần như không làm giá nhảy; giá tăng khớp với dòng tiền nhiều ví. |
| **LP đã khoá/burn** | Token LP gửi vào địa chỉ burn hoặc locker công khai còn hạn: rút LP không khả thi. |
| **Pool mới, volume nhỏ** | Volume < vài trăm USD làm phần trăm thay đổi rất lớn (rule sàng lọc dễ gắn cờ nhầm). |
| **Giảm giá do thị trường chung** | Mục 3 #7: token cùng chuỗi cùng sụp. |

## 5. Tiêu chí riêng theo loại sự kiện

Cột `question` trong file mù của bạn cho biết loại câu hỏi (`wash_trading`, `lpi`, `rug_pull`, `pump_dump`, `general_review`, `silent_after_cutoff`); tên `event_type` dưới đây là nhãn phân tích trong `sample.csv`, bạn không thấy trong file của mình và không được dùng nó để đoán đáp án. Các ngưỡng của rule nằm ở `configs/thresholds.yaml` (mặc định theo paper) và `docs/INDICATORS_*.md`; ở đây là câu hỏi cho người gán.

### 5.1 Wash trading: `wash_event`, `wash_flagged_phase2_rejected`, `wash_flagged_unverifiable`, `wash_sensitivity_only`

Rule: volume tăng > 500% và |giá| < 5% (sàng lọc), rồi xác minh bằng swap theo ba dấu hiệu.

| Dấu hiệu | Câu hỏi | Hướng gán |
|---|---|---|
| **Zero-risk** (cùng maker mua và bán lượng gần bằng nhau trong ngày, chênh ≤ 2%) | Các maker này là ví thường (tuần hoàn, nhiều token) hay ví chuyên token này, mới tạo? Họ có lợi gì? | Ví mới, chỉ dùng cho token này, lặp lại: `clear`/`possible`. Ví market maker lâu đời: `possible`/`legit`. |
| **Circular volume** (≥ 99% volume ngày từ maker vừa mua vừa bán) | Có phải 1–3 ví tạo gần hết volume? | Có và cùng nguồn vốn: `clear`. |
| **Coordinated network** (cùng nhóm maker lặp lại ở nhiều ngày wash) | Nhóm maker có liên hệ chuyển tiền? | Có liên hệ công khai: `clear`; chỉ trùng ví: `possible`. |

Ví dụ đời thường: hai bạn trong lớp đổi qua đổi lại cùng một thẻ bài, rồi đếm "đã đổi 100 lần" để khoe lớp sôi động.

- Với ca wash (sửa 03/12 theo review), link `tx1..3` cũng là các swap lớn nhất trong cửa sổ như mọi ca khác. Các ví cần mở là bảng "Top 10 ví" của hồ sơ. File mù không cho biết ví nào đã bị rule gắn cờ.
- `wash_flagged_phase2_rejected` (pha 2 bác), `wash_flagged_unverifiable` và `wash_sensitivity_only` là ca rule **chưa** xác nhận. Gán theo bằng chứng thực tế, không mặc định `legit`. Đây là cơ hội để biết rule bỏ sót hay đúng khi từ chối.
- `wash_flagged_unverifiable`: chưa có swap để xác minh bằng dữ liệu của nhóm; tự xem explorer.

### 5.2 LPI (liquidity-pool price inflation): `lpi_phase1_flag_phase2_rejected`, `lpi_phase1_flag_unverifiable`, `lpi_event`

Rule: giá tăng > 100% trong ngày với volume tăng ≤ 20% (hoặc volume < $1.000), rồi buy ≥ 90% volume và ≤ 10 trader. Gán theo bằng chứng thực tế của từng ca, không theo suy đoán về kết luận của rule.

Câu hỏi: giá nhảy do **một vài lệnh mua lớn trong pool rất mỏng** (price impact cao, ít ví) hay do nhiều ví mua? LP có vừa bị rút hoặc vừa thêm? Số swap, ví duy nhất và tỷ lệ mua trong cửa sổ có trong `facts` và hồ sơ.
- Vài ví mua gần hết, pool mỏng, giá nhảy rồi đứng: `clear`/`possible`.
- Nhiều trader, buy ratio gần 50%, có tin tức/niêm yết: `legit`.

Ví dụ đời thường: chợ chỉ bán 100 quả cam, một người mua 50 quả nên giá nhảy gấp mấy lần, rồi dán biển "giá cam tăng 300%".

### 5.3 Rug pull: `rug_confirmed`, `rug_unconfirmed` (một ca/pool; nhiều ngày sập của cùng pool được gộp và ghi trong `facts`)

Rule: giá giảm > 99% trong 1 ngày (giá đóng cửa so với ngày trước, tức gần như về 0, không phải "−100%" tuyệt đối) và volume các ngày sau < 1% volume ngày sập. Đây là nhãn kết cục (token đã chết), **chưa** nói ai làm gì.

Câu hỏi: **có rút thanh khoản (Burn/remove liquidity) bởi creator hoặc ví gắn với creator ngay trước/trong ngày sập không?** Creator có bán phần lớn token trước đó không? Token sụp có phải do thị trường chung?
- Creator/ví liên quan rút LP hoặc bán gần hết, rồi sập: `clear`.
- Sập nhưng không ghi được bằng chứng hành vi (a)–(d) nào: `legit` (ghi bối cảnh thị trường chung vào note); không xem được mục then chốt: `unclear` (Mục 2.0, 2.4).
- `rug_unconfirmed` là ca thiếu nến sau ngày sập nên rule chưa xác nhận được: vẫn gán theo bằng chứng.

Ví dụ đời thường: chủ quán gom tiền cọc rồi đóng cửa biến mất (rút LP), khác với quán đóng vì cả khu phố mất điện (thị trường chung).

### 5.4 Pump & dump: `pump_dump_event` (sau cutoff, ngoài cửa sổ swap đã thu: thường chỉ có link token/pool) và `pump_dump_event_pre_cutoff` (kết thúc trước cutoff, có swap trong đợt nên có link tx)

Rule hiện hành (nến giờ, `configs/thresholds.yaml`, chốt 2026-12-02): RSI (chu kỳ 6) tại đỉnh **≥ 80**; từ đỉnh lùi **23 nến** (theo vị trí, như mã của tác giả) để tìm đáy cục bộ; pump ≥ 50% từ đáy đó với volume trung bình pha pump tăng ≥ 500% so với trước; sau đỉnh dump ≥ 30% trong ≤ 48 giờ; volume trung bình sau dump < 50% volume pha pump. Vì lùi theo số nến và nến giờ không giao dịch bị bỏ, **thời gian pump thực tế có thể vượt 24 giờ** (ví dụ 71–93 giờ trong mẫu); đó là hành vi của rule, không phải lỗi dữ liệu. Các đợt chồng nhau được gộp thành một.

Câu hỏi: ai mua ở đáy pump và ai bán ở đỉnh? Có ví tích luỹ trước pump rồi bán trong dump (cùng cụm cấp vốn)? Có tin tức/lan truyền thật? Hay chỉ là biến động giá của token đầu cơ có nhiều holder độc lập (nhiều memecoin thật cũng pump rồi giảm)?
- Cụm ví mua sớm rồi bán ra đỉnh, holder còn lại thua: `clear`/`possible`.
- Nhiều ví độc lập, thanh khoản sâu, không cụm: `legit`.

Ví dụ đời thường: nhóm người rủ nhau mua gom, tung tin, bán hết khi dân ngoài đổ xô vào mua.

### 5.5 Ca xem tổng thể (`general_review`) và ca diễn biến sau cutoff (`silent_after_cutoff`)

Không có sự kiện cụ thể của một indicator; cần xem **tổng thể** token tại cutoff (hoặc diễn biến sau cutoff) và quyết định có dấu hiệu hành vi đáng ngờ bị bỏ sót hay có giải thích hợp lệ rõ ràng. Với **mọi** ca `general_review` làm checklist Mục 3 các mục **1, 2, 3, 5, 6** (creator, lịch sử LP, ví giao dịch qua lại, holder, tin tức/niêm yết) trước khi gán `legit`; nến ngày trong hồ sơ chỉ là bối cảnh. Token giá tăng mạnh vẫn cần bằng chứng hành vi để gán `clear`/`possible`, và cần giải thích hợp lệ cụ thể để gán `legit`.

Ca `silent_after_cutoff`: sau ngày cutoff giao dịch/nến có ngừng đột ngột hoặc có nến bất thường (giá nhảy phi lý, có thể là nến lỗi của nguồn dữ liệu) không? Nếu ngừng: có ví rút thanh khoản/bán lớn hay token chết tự nhiên? Hồ sơ cho nến tới cutoff + 30 ngày; swap chỉ phủ tới cutoff nên phải xem explorer. "Im lặng" không tự nó là thao túng.

Ví dụ đời thường: kiểm tra một cửa hàng "không có gì bất thường" bằng cách xem chủ cửa hàng, sổ quỹ, khách ra vào, thay vì chỉ nhìn doanh thu.

## 6. Quy trình 2 người gán (thiết kế B: chia đôi + ca chung)

Mẫu **73 ca**. Cột `assigned_to` trong `sample.csv` có 3 giá trị:
- `annotator1` / `annotator2`: ca riêng, **chỉ người đó** gán (mỗi người 22 ca riêng).
- `both`: **29 ca chung** (chọn phân tầng, mọi tầng có mặt), cả hai gán **độc lập**, không xem nhãn của nhau.

Mỗi người nhận một file mù riêng, chỉ chứa ca riêng của mình + 29 ca chung (51 ca): `validation/blind_annotator1.csv`, `blind_annotator2.csv`. Cả hai file không nói ca nào là ca chung.

1. **Chuẩn bị:** đọc codebook, thống nhất cách hiểu các nhãn (không bàn từng ca). Mỗi người mở file của mình (không mở `validation/sample.csv`, `validation/sample_meta.json`, `validation/ANALYST_NOTES.md`, `validation/dossiers_meta.json`, thư mục `docs/reviews/`) và chỉ điền cột của mình: `label_annotatorN` (+ `note_annotatorN`, `annotatorN` = tên viết tắt).
2. **Lượt 1 (độc lập):** mỗi người gán toàn bộ 51 ca của mình, dùng hồ sơ bằng chứng trong cột `dossier` và explorer (ước lượng 15–20 phút/ca; reviewer đếm bước 16–22 phút, chưa đo; đo lại sau ngày đầu; trần 20 phút/ca, hết giờ thì gán theo quy tắc nhãn và ghi lý do; lượt 1 khoảng 13–17 giờ/người. Lịch: PLAN Mục 8 ghi 10–17/12; nhóm bắt đầu sớm 07/12; **lượt 1 xong 13/12**, gán lại 16/12 (≥ 3 ngày), họp 16–17/12, cổng ✋ 17/12). "Người phân tích" = agent (Claude Code/Codex) chạy script theo yêu cầu của nhóm. Ghi ngắn bằng chứng và mục checklist đã xem vào `note`. Không bàn về ca nào trước khi cả hai xong lượt 1.
3. **Gán lại 20%** (sửa 03/12 theo review: đứng trước họp thống nhất): mỗi người gán lại 20% số ca của mình (10 ca) **sau ≥ 3 ngày**. Danh sách ca gán lại được sinh **sau lượt 1** bằng `scripts/make_relabel_files.py` thành file riêng `validation/relabel_annotator1.csv` / `relabel_annotator2.csv` (chỉ có câu hỏi, dữ kiện, link, hồ sơ; không có nhãn hay ghi chú cũ; file lượt 1 không báo trước ca nào sẽ gán lại). Điền `label_relabel_annotatorN` trong file đó, không mở lại nhãn lượt 1. Mục đích: đo tính nhất quán của chính mình (kappa giữa nhãn lần 1 và lần 2 của một người; với n = 10 chỉ là chỉ báo thô). Chưa họp ca nào trước khi cả hai nộp xong file gán lại, vì ca gán lại có thể là ca chung.
4. **Kappa:** tính **chỉ trên 29 ca chung**, bằng nhãn lượt 1 của hai người (`scripts/compute_kappa.py`, do agent chạy). `kappa_report.md` chỉ mở sau khi cả hai xong lượt 1 và gán lại; agent trích danh sách `sample_id` ca bất đồng để họp. Nếu kappa 4 nhãn < 0,4 thì 2 người họp, xem các ca bất đồng, **làm rõ tiêu chí trong codebook** (ghi ngày và nội dung ở Mục 10). Nếu làm rõ tiêu chí làm đổi cách hiểu nhãn thì cả hai gán lại các ca bất đồng bằng tiêu chí mới; nhãn lượt 1 giữ nguyên để báo kappa lượt 1. Đừng sửa nhãn lượt 1 để kappa đẹp. 29 ca là mẫu nhỏ: báo kappa kèm số ca và khoảng dao động rộng.
5. **Thống nhất ca chung (consensus, sau gán lại và kappa):** với ca chung bất đồng, hai người họp, thống nhất bằng chứng và điền nhãn thống nhất vào cột `label_consensus` (+ `note_consensus`) bằng file `consensus.csv` (cột `sample_id,label_consensus,note_consensus`, truyền cho `compute_kappa.py --consensus`). **Nhãn lượt 1 của mỗi người vẫn giữ nguyên** (kappa tính trên đó). Ca chung hai người trùng nhãn thì dùng nhãn đó, không cần họp. Ca không thống nhất được: không có nhãn cuối, báo cáo trong phần hạn chế.
6. **Nhãn cuối** của mỗi ca: ca riêng lấy nhãn của người được giao; ca chung lấy nhãn thống nhất (hoặc nhãn trùng). Precision và false positive/negative tính trên nhãn cuối.

## 7. Cohen's kappa

- **Như trẻ 5 tuổi:** hai bạn chấm cùng bài; kappa cho biết hai bạn trùng nhau nhiều hơn mức "đoán bừa" đến đâu.
- **Học thuật:** κ = (p_o − p_e) / (1 − p_e). p_o là tỷ lệ hai người cùng nhãn; p_e là tỷ lệ trùng kỳ vọng nếu mỗi người gán ngẫu nhiên theo tần suất nhãn của chính mình (p_e = Σ_k p1k · p2k). κ = 1: trùng hoàn toàn; 0: như đoán; < 0: tệ hơn đoán.
- **Ví dụ tay:** 50 ca; cả hai nói "có dấu hiệu" 20, người 1 có/người 2 không 5, người 1 không/người 2 có 10, cả hai không 15. p_o = 35/50 = 0,7. Người 1 nói có 25/50 = 0,5, người 2 nói có 30/50 = 0,6; p_e = 0,5·0,6 + 0,5·0,4 = 0,5. κ = (0,7 − 0,5)/(1 − 0,5) = 0,4 (kiểm trong `tests/test_kappa.py`).
- Cách đọc thường dùng (Landis & Koch, tham khảo): 0,41–0,60 trung bình; 0,61–0,80 đáng kể; > 0,80 gần hoàn hảo. Không có ngưỡng "đạt" trong PLAN; báo số thật.
- Công cụ tính cả kappa 4 nhãn và kappa nhị phân (có dấu hiệu = `clear`|`possible` so với `legit`, bỏ `unclear`), **chỉ trên 29 ca chung**. Mẫu nhỏ nên báo kèm số ca; kappa dao động nhiều (mất cân bằng nhãn cũng làm kappa thấp dù hai người trùng nhiều).

## 8. Precision thực tế

Do người phân tích tính trên **nhãn cuối** (Mục 6, bước 6), tách theo nhóm và loại sự kiện. Mẫu rất nhỏ: báo số ca kèm tỷ lệ, không báo tỷ lệ trần. Chi tiết (tầng, nhóm, cách tách) nằm trong `validation/ANALYST_NOTES.md`, người gán không đọc.

## 9. Lưu ý chung và hạn chế

- Mẫu 73 ca lấy từ train + validation, không có test (test chạy một lần cuối). Với cỡ mẫu này nhiều indicator có rất ít ca (dưới 5): báo "không ước lượng được" đúng như vậy.
- Mọi ca có câu hỏi `pump_dump` đều là ca rule đã gắn cờ (mẫu không có ca pump & dump âm tính): không đo được thiên lệch xác nhận cho indicator này. Các câu hỏi `wash_trading`, `lpi`, `rug_pull` cũng chủ yếu là ca rule đã gắn cờ ở pha sàng lọc.
- Cửa sổ của ca và câu hỏi cho biết loại ca; không dùng chúng để đoán đáp án.
- Mỗi người chỉ gán 51/73 ca; ca riêng không có người thứ hai kiểm, nên chất lượng nhãn dựa vào kappa trên 29 ca chung và nhãn gán lại 20% (10 ca: chỉ báo thô).
- Hồ sơ bằng chứng chỉ gom dữ liệu đã thu: Solana không có sự kiện thêm/rút LP; V3/V4 không có token LP; số liệu LP/Mint/Burn dừng ở cutoff; swap chỉ phủ 7 ngày tới cutoff; holder có thể thiếu. Phần thiếu ghi rõ trong từng hồ sơ: đừng suy diễn, tự xem explorer.
- Ca không có swap đã thu trong cửa sổ (12 ca ở lần sinh này) có dòng "Lưu ý" dưới câu hỏi: câu hỏi về ví không trả lời được từ hồ sơ; xem explorer. **Dòng "Lưu ý" đó viết trước khi nhóm chốt Mục 2.4 (hồ sơ đã đóng băng): áp dụng Mục 2.4**, tức chỉ `unclear` khi explorer cũng không cho xem được ví giao dịch; xem được mà không thấy bằng chứng thì `legit`. Pool Uniswap V4 không có trang địa chỉ, hồ sơ chỉ ghi pool id.
- **Mốc "ngày giao dịch đầy đủ đầu tiên" trong `facts` (sửa 03/12 theo review V1):** với token đã giao dịch từ trước khi dữ liệu nến bắt đầu, mốc này là **nến đầu tiên trong dữ liệu (2026-05-26)**, không phải ngày token ra đời. Khi đó "giá thay đổi tích luỹ" chỉ tính từ 26/05/2026.
- Số swap trong hồ sơ đếm từng log Swap (một giao dịch có thể có nhiều log của cùng pool, ví dụ hook của pool V4); số giao dịch duy nhất ghi riêng.
- Ghi vào báo cáo: đây là "kiểm tra thủ công", khác "đối chiếu tự động" ở cổng Solana 30/11.
- **Điểm đóng băng:** sau khi người đầu tiên bắt đầu gán nhãn, không sinh lại mẫu hay hồ sơ (xem `validation/README_manual_validation.md`).

## 10. Nhật ký sửa codebook

- 2026-12-03 (nhóm chốt theo review hướng dẫn, trước khi ai gán): thêm Mục 2.0 (định nghĩa bằng chứng hành vi (a)–(d), danh sách không tính, quy tắc `possible`/`legit`); viết lại tiêu chí `unclear` (Mục 2.4: chỉ khi không xem được mục then chốt; 5 ví đầu là đủ); Mục 5.3 "sập không thấy hành vi" → `legit`; dòng "Lưu ý" của 12 hồ sơ theo Mục 2.4. Thêm 2 ca làm nóng ngoài mẫu (`validation/warmup/`, không tính kappa). Chưa có nhãn nào được gán.

- 2026-12-03 (sửa theo review độc lập): `facts` không có địa chỉ maker (Mục 5.1); thứ tự lượt 1 → gán lại → họp thống nhất; thời lượng 15–20 phút/ca, lượt 1 13–17 giờ; #3 bắt buộc cả pump_dump; chỉ nhận mã nhãn tiếng Anh; bỏ tên tầng khỏi codebook (chuyển sang `ANALYST_NOTES.md`). Chưa có nhãn nào được gán.
- 2026-12-03 (lần 4, trước khi ai gán): mở rộng mẫu 65 → 73 ca (thêm 3 tầng đối chứng và bỏ sót/báo nhầm của detector, chi tiết trong `validation/ANALYST_NOTES.md`; câu hỏi và kiểu hồ sơ như các ca `general_review` khác); 29 ca chung, mỗi người 51 ca (22 riêng); gán lại 10 ca/người; hồ sơ ca không có swap trong cửa sổ có dòng "Lưu ý" trung lập; thống nhất danh sách file người gán không mở. Chưa có nhãn nào được gán.
- 2026-12-03: bản nháp đầu; sửa sau rà soát độc lập (tách ghi chú từng người, file mù, tầng `phase2_rejected`, quy tắc nhóm C, mô tả rule pump & dump hiện hành, quy tắc gán lại sau làm rõ). Chưa có nhãn nào được gán.
- 2026-12-03 (lần 3, sau rà soát vòng 2): `facts` dùng một mẫu câu chung cho mọi tầng; bỏ khỏi codebook các câu nói trước kết luận rule và chi tiết tầng (chuyển sang `validation/ANALYST_NOTES.md`, người gán không đọc); mọi `general_review` làm checklist 1, 2, 3, 5, 6; gán lại 20% bằng file riêng sinh sau lượt 1; ước lượng thời gian 8–11 giờ lượt 1; ghi hạn chế pump & dump; thêm điểm đóng băng (README). Chưa có nhãn nào được gán.
- 2026-12-03 (lần 2): theo quyết định của sinh viên chuyển sang thiết kế B (chia đôi + 25 ca chung, hai file mù `blind_annotator1/2.csv`), mẫu 65 ca, phân tầng theo detector (tên tầng: xem `validation/ANALYST_NOTES.md`), thêm hồ sơ bằng chứng `validation/dossiers/`. Kappa chỉ trên ca chung; nhãn cuối = nhãn người được giao hoặc nhãn thống nhất. Chưa có nhãn nào được gán.
