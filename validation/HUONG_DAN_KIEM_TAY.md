# Hướng dẫn kiểm tra thủ công (manual validation) từng bước

Dành cho 2 bạn nhóm 13. Đọc hết file này một lượt (khoảng 20 phút) trước khi gán ca đầu tiên. Tiêu chí chi tiết nằm ở `docs/ANNOTATION_CODEBOOK.md` (nguồn chính; khi file này và codebook khác nhau thì theo codebook). Quy trình/file kỹ thuật: `validation/README_manual_validation.md`.

Số liệu mẫu: **73 ca** = **29 ca chung** (cả hai cùng gán, độc lập) + **22 ca riêng mỗi người**. Mỗi người gán **51 ca** (22 + 29). Kiểm tra lại số dòng trong file của bạn (không tính dòng tiêu đề) trước khi bắt đầu; nếu khác 51, báo người phân tích, đừng tự đoán.

---

## 1. Kiểm tay để làm gì

Detector và các rule (wash trading, LPI, rug pull, pump & dump) chỉ là **máy đoán**. Để biết máy đoán đúng bao nhiêu (precision thực tế), cần người xem **bằng chứng hành vi công khai** (ví nào mua bán, pool ra sao, creator làm gì) rồi cho nhãn. Đây cũng là phần "không bao giờ cắt" của đồ án.

- **Vì sao gán độc lập và mù?** Nếu bạn biết máy nói gì, hoặc biết bạn kia gán gì, bạn sẽ bị kéo theo, và con số precision/kappa mất ý nghĩa. Vì vậy file của bạn đã được lược bỏ tầng mẫu, loại sự kiện, điểm model. Bạn phải gán chỉ từ bằng chứng.
- **Vì sao có ca "trông bình thường"?** Mẫu cố ý có cả ca rule/model chấm rủi ro thấp, token hợp lệ, token tăng mạnh nhưng không cờ. Nếu chỉ có ca đáng ngờ thì không đo được máy nhầm hay bỏ sót. **Đừng cho rằng ca nào cũng có vấn đề**: `legit` là nhãn hoàn toàn bình thường và quan trọng.
- Không có đáp án "đúng sẵn". Việc của bạn là ghi nhãn trung thực theo bằng chứng đã thấy.

---

## 2. Chuẩn bị

### 2.1 File của ai

| Người | File điền nhãn | Hồ sơ bằng chứng |
|---|---|---|
| Người 1 | `validation/blind_annotator1.csv` | `validation/dossiers/<sample_id>.md` |
| Người 2 | `validation/blind_annotator2.csv` | như trên |

**Người phân tích** (sửa 03/12 theo review) = agent (Claude Code/Codex) chạy script theo yêu cầu của nhóm. Hai bạn không tự chạy `compute_kappa.py` hay `make_relabel_files.py`. Trong lúc gán, agent không in điểm, cờ hay tên tầng của token trong mẫu ra khung chat.

Cột bạn **được** điền (N = số của bạn): `annotatorN` (tên viết tắt), `label_annotatorN`, `note_annotatorN`. Các cột còn lại (`sample_id, chain, token_address, pool_address, question, event_day, facts, links, dossier`) **chỉ đọc**.

### 2.2 KHÔNG mở các file sau (kể cả "liếc qua")

Chúng chứa tầng mẫu, điểm model, kết luận của rule, hoặc ai được giao ca nào. Mở là phá tính mù, mẫu của bạn sẽ không dùng được.

- `validation/sample.csv`
- Cả thư mục `docs/reviews/` (các bản review có ghi mã ca kèm tầng mẫu)
- **Mọi file khác trong `docs/` và `ppt_slide/`** ngoài `docs/ANNOTATION_CODEBOOK.md` (một số file như `FEATURES.md`, `EVM_ONCHAIN.md`, `INDICATORS_WASH.md`, `LOG.md`, `report_baocaocuoiky.md` có nhắc địa chỉ token trong mẫu kèm kết quả rule), cho tới khi xong lượt gán lại
- `validation/ANALYST_NOTES.md`
- `validation/sample_meta.json`
- `validation/dossiers_meta.json`
- `validation/warmup/ANALYST_WARMUP.md` (ghi chú người phân tích về 2 ca làm nóng)
- `validation/kappa_report.md` (nếu sau này có): chỉ mở sau khi cả hai đã xong cả lượt 1 và lượt gán lại. Danh sách ca bất đồng do agent trích ra để họp
- Mọi file output của model/detector, và `docs/INDICATORS_*.md`, `docs/LOG.md` phần nói về mẫu (nếu tò mò, đọc sau khi xong lượt 1 và lượt gán lại)
- File nhãn của người kia (`blind_annotator{số kia}.csv`, `relabel_annotator{số kia}.csv`)

Cũng **không chạy lại** `make_validation_sample.py`, `make_dossiers.py` (có điểm đóng băng; xem README).

### 2.3 Mở CSV an toàn

CSV là file bảng thuần chữ. Công cụ mở sai sẽ làm hỏng dữ liệu.

- **Khuyên dùng:** Google Sheets (File → Import → Upload, "Separator: Comma", tắt "Convert text to numbers, dates, and formulas"), hoặc LibreOffice Calc, hoặc Numbers.
- **Cẩn thận với Excel:** Excel hay (1) biến địa chỉ/tx hash dài thành dạng khoa học `1.23E+45` hoặc làm tròn, (2) làm vỡ chữ tiếng Việt nếu mở bằng double-click (không phải UTF-8), (3) tự đổi dạng ngày. Nếu bắt buộc dùng Excel: dùng Data → From Text/CSV, chọn encoding **UTF-8**, đặt mọi cột là Text.
- **Xuất lại:** khi lưu, chọn **CSV UTF-8 (Comma delimited)**. Google Sheets: File → Download → Comma Separated Values (.csv). LibreOffice: Save As → Text CSV, tick "Edit filter settings", Character set = UTF-8, Quote all text cells = có.
- **Không đổi tên cột, không thêm/xoá cột.** Không đổi `sample_id`. Không xoá dòng. Sắp xếp lại dòng thì được trong Sheets miễn là **cả hàng** di chuyển cùng nhau (chọn cả bảng rồi sort); an toàn nhất là không sắp xếp.
- **Nhãn viết thường đúng mã**: `clear`, `possible`, `legit`, `unclear` (không dấu cách thừa, không viết hoa).
- Cẩn thận ngắt dòng trong ô: ghi chú nên một dòng.
- Ghi chú không bắt đầu bằng `=`, `+`, `-`, `@`: Sheets/Excel sẽ hiểu là công thức (sửa 03/12 theo review).
- Trong `facts`, "giá thay đổi tích luỹ từ ngày giao dịch đầy đủ đầu tiên": với token đã giao dịch từ trước khi dữ liệu nến bắt đầu, mốc là **nến đầu tiên trong dữ liệu (2026-05-26)**, không phải ngày token ra đời (codebook Mục 9).
- Trong cột `facts`, số có hai kiểu: "+9,426.4%" (dấu phẩy ngăn nghìn) và "≤ -99,99%" (dấu phẩy thập phân). Đọc theo ngữ cảnh.
- Cách nộp: file đi từ máy của bạn về thư mục `validation/` của repo chung, đúng tên `blind_annotatorN.csv`; báo người phân tích khi đã chép xong (file mù và hồ sơ chưa được git theo dõi, nên chép tay hoặc gửi trực tiếp).

### 2.4 Sao lưu

Trước khi gán: copy file thành `blind_annotatorN_goc.csv` để ngoài thư mục `validation/` (ví dụ thư mục riêng của bạn). Mỗi cuối buổi copy thêm bản `blind_annotatorN_YYYYMMDD.csv`. Chỉ file đúng tên `blind_annotatorN.csv` trong `validation/` là file nộp.

---

## 3. Quy trình cho MỘT ca (ước lượng 15–20 phút)

Thời lượng là **ước lượng** (reviewer đếm bước 16–22 phút/ca, chưa đo). Đo lại sau ngày đầu. **Trần 20 phút/ca**: hết giờ thì gán theo quy tắc nhãn (Mục 4) và ghi lý do vào note (sửa 03/12 theo review).

Ví dụ: bạn đang ở dòng có `sample_id = S01b2d0`.

**Bước 1. Đọc câu hỏi.** Cột `question` cho biết loại câu hỏi (`wash_trading`, `lpi`, `rug_pull`, `pump_dump`, `general_review`, `silent_after_cutoff`), `event_day` là ngày cần xem, `facts` là số liệu trung lập. Loại câu hỏi **chỉ cho biết cần soi gì**, không phải đáp án. Câu hỏi `wash_trading` không có nghĩa là ca đó đúng là wash.

**Bước 2. Mở hồ sơ.** Mở `validation/dossiers/<sample_id>.md` (cột `dossier`). Đọc theo thứ tự:
1. *Thông tin chung* (chuỗi, token, pool, cutoff, cửa sổ).
2. *Câu hỏi cần trả lời* (gợi ý chính xác hơn cột `question`).
3. *Nến ngày/giờ*: giá, volume, thay đổi, để hiểu bối cảnh (chỉ là bối cảnh).
4. *Ví giao dịch trong cửa sổ*: số swap, số ví duy nhất, tỷ lệ mua, **top 10 ví** với cột "cân bằng mua/bán" (gần 1 = mua và bán lượng gần bằng nhau).
5. *Thanh khoản*, *Holder tại cutoff*, *Creator*.
6. **Mục "Dữ liệu không có / hạn chế"**: đọc kỹ. Phần nào hồ sơ không có thì **không được suy diễn**, phải tự xem explorer.

**Bước 3. Mở explorer** và làm checklist (codebook Mục 3). Mở link trong cột `links` hoặc mục "Link explorer" của hồ sơ. Explorer: Etherscan (Ethereum), Basescan (Base), Solscan (Solana). Hồ sơ **không** có link GeckoTerminal; muốn xem biểu đồ pool thì tự tìm trên geckoterminal.com bằng địa chỉ pool (dán vào ô tìm kiếm).

| # | Việc | Làm cụ thể | Bắt buộc |
|---|---|---|---|
| 1 | Ví creator | Trang token → tìm ví tạo (hồ sơ có sẵn). Mở trang ví creator, xem tab giao dịch/ token transfers: có tạo nhiều token khác không? Có bán/chuyển phần lớn supply của token này không? | Có |
| 2 | Lịch sử thanh khoản | Trang pool, tìm giao dịch thêm/rút thanh khoản (Add/Remove liquidity, Mint/Burn): ai làm, lúc nào, có ngay trước khi giá sụp không? LP có được khoá/burn không? | Có |
| 3 | Ví mua bán qua lại | Mở 3 đến 5 ví đầu của bảng top ví (link có sẵn): họ chỉ giao dịch token này, hay giao dịch hàng chục token? Ví mới tạo hay lâu đời? Mua và bán lặp lại nhiều ngày không? | Có với ca wash/LPI/pump_dump (bắt buộc cả 3 loại) |
| 4 | Nguồn cấp vốn | Trang ví đáng ngờ → giao dịch đến sớm nhất: ai gửi ETH/SOL đầu tiên? Nhiều ví có cùng một nguồn không? | Nên có |
| 5 | Holder | Tab Holders của token: top holder là pool/burn/creator/ví mới? (Tab này là trạng thái **hôm nay**; holder tại cutoff lấy từ hồ sơ) | Nên có |
| 6 | Tin tức / niêm yết | Lấy tên token từ trang token trên explorer. Tìm tên + địa chỉ contract trên CoinGecko/CoinMarketCap (mục Markets) và trang thông báo của sàn lớn, trong ±3 ngày quanh `event_day`. Tối đa 5 phút; không thấy thì ghi "#6: không tìm thấy thông báo chính thức". Không bấm link website/mạng xã hội trên trang token | Có với ca giá/volume tăng mạnh |
| 7 | Bối cảnh thị trường | Xem giá ETH hoặc SOL (theo chuỗi của ca) đổi bao nhiêu % trong ngày đó; ghi con số vào note | Với ca rug/sụp giá |

Với mọi ca `general_review` bắt buộc làm các mục **1, 2, 3, 5, 6** trước khi gán `legit`.

**Bước 4. Loại trừ giải thích hợp lệ** (codebook Mục 4): market maker, bot arbitrage, niêm yết CEX/tin thật, holder phân tán, thanh khoản sâu, LP đã khoá, pool mới volume nhỏ, thị trường chung giảm.

**Bước 5. Chọn nhãn** theo bảng ở Mục 4 bên dưới.

**Bước 6. Ghi ghi chú ngắn có bằng chứng** vào `note_annotatorN` và điền `annotatorN` (tên viết tắt) + `label_annotatorN`.

### Ghi chú tốt và chưa tốt (ví dụ GIẢ ĐỊNH, không phải ca thật)

Ghi chú tốt (ngắn, nêu mục đã xem, ví/ngày/tx cụ thể, nêu cả giải thích hợp lệ đã loại):

> "Đã xem #1,2,3,4. Ví 0xabcd…12 và 0x9876…ef cùng nhận 0,05 ETH đầu tiên từ 0x1111…aa (ngày 12/06). Cả hai mua rồi bán lượng gần bằng nhau 6 lần trong ngày event; 2 ví này chiếm ~70% volume. Chỉ giao dịch token này. Creator chưa rút LP. Chưa thấy tin tức. -> clear."

> "Đã xem #1,2,3,5,6. Top ví là ví giao dịch hàng chục token (có vẻ bot arbitrage, mua pool này bán pool kia cùng tx 0xaaaa…). Holder phân tán (top-10 ~9%). LP burn (tx 0xbbbb…). Có thông báo niêm yết trên sàn lớn ngày 14/06. -> legit."

Ghi chú chưa tốt (không dùng được để kiểm lại, hoặc chỉ dựa vào giá):

> "giá tăng mạnh nên đáng ngờ" (giá tăng không phải bằng chứng)
> "trông giống lừa đảo" (cảm giác, từ cấm; không có ví, tx hay ngày)
> "ok" (không nói đã xem gì)

Nếu chọn `unclear`, ghi **vì sao** không xem được mục then chốt (ví dụ "Solscan không mở được trang tx của pool, không xem được ví giao dịch"). "Quá nhiều giao dịch" không phải lý do: mở 5 ví đầu bảng Top 10 ví là đủ (codebook Mục 2.4).

---

## 4. Bảng nhãn và tiêu chí

Codebook Mục 2 là nguồn chính. Tóm tắt:

| Nhãn (mã) | Khi nào chọn | Ví dụ đời thường |
|---|---|---|
| `clear` (manipulation rõ) | Có **ít nhất hai** bằng chứng hành vi độc lập, hoặc một bằng chứng trực tiếp không còn cách giải thích hợp lý khác, **và** đã loại trừ giải thích hợp lệ | Camera cho thấy chủ quán nhờ 3 người quen mua đi bán lại một món để giả vờ đông khách |
| `possible` (có khả năng) | Ghi được **một** bằng chứng hành vi loại (a)–(d) (codebook Mục 2.0) kèm địa chỉ + ngày/tx, và chưa loại trừ hết giải thích hợp lệ | Một khách ngày nào cũng mua rồi trả đúng món đó, chưa biết lý do |
| `legit` (hợp lệ) | Đã làm checklist và thấy giải thích hợp lệ rõ ràng, **hoặc** xem đủ mục bắt buộc mà không có bằng chứng hành vi nào | Quán đông vì được báo địa phương khen, khách khác nhau, ai cũng trả tiền thật |
| `unclear` (không rõ) | **Không xem được mục then chốt** của câu hỏi ở cả hồ sơ lẫn explorer (codebook Mục 2.4). Xem được mà không thấy dấu hiệu thì là `legit` | Camera quán hỏng đúng giờ đó |

### Quy tắc quan trọng

- **Bằng chứng hành vi chỉ gồm 4 loại** (codebook Mục 2.0, nhóm chốt 03/12): (a) cùng ví/cụm ví mua rồi bán lượng gần bằng nhau, lặp ≥ 2 lần trong ngày hoặc ở ≥ 2 ngày; (b) ≥ 2 ví giao dịch token nhận vốn đầu tiên từ cùng một ví; (c) creator hoặc ví nhận token thẳng từ creator rút thanh khoản / bán phần lớn; (d) ≤ 3 ví tạo phần lớn volume mua trong ngày giá nhảy. **Không tính:** giá/volume tăng giảm mạnh, LP chưa khoá, top-10 nắm nhiều, ví mới, ví chỉ mua 1 lần bán 1 lần.
- **Lưỡng lự giữa `possible` và `legit`:** ghi được ≥ 1 bằng chứng (a)–(d) kèm địa chỉ + ngày/tx thì `possible`; không ghi được thì `legit`.
- **Dòng "Lưu ý" trong 12 hồ sơ không có swap** ("nếu không đủ bằng chứng thì chọn `unclear`") viết trước quy tắc mới: theo codebook Mục 2.4, chỉ `unclear` khi explorer cũng không cho xem được ví giao dịch.
- **Lưỡng lự giữa `clear` và `possible` thì chọn `possible`.** `unclear` chỉ dành cho thiếu dữ liệu, không phải cho "chưa quyết được". Ca `unclear` bị loại khỏi mẫu số precision.
- **Giá tăng mạnh không phải bằng chứng.** Giá +300% chỉ là bối cảnh. Muốn gán `clear`/`possible` phải có ít nhất một bằng chứng hành vi ghi được (ví nào, giao dịch nào, pool nào). Ngược lại muốn gán `legit` cho token tăng mạnh phải nêu giải thích hợp lệ cụ thể.
- **Giảm giá mạnh cũng không phải bằng chứng**: so với thị trường chung (mục #7), tìm hành vi rút LP/bán lớn.
- **Dùng từ**: "dấu hiệu", "rủi ro", "nhất quán với thao túng". **Không viết "lừa đảo", "scammer"** khi chưa có bằng chứng hành vi.
- **Không doxxing**: không tìm tên/mạng xã hội cá nhân/danh tính chủ ví, không ghi chúng vào note. Chỉ dùng nhãn công khai của explorer cho contract/sàn/router/địa chỉ burn để loại trừ giải thích hợp lệ. Tin tức/niêm yết chỉ lấy từ thông báo chính thức của dự án hoặc sàn.
- **Chỉ đọc**: không giao dịch, không kết nối ví (không bấm "Connect wallet"), không gọi hàm contract ("Write Contract" tuyệt đối không dùng), không nhận airdrop, không click link lạ trong trang token (có thể là trang giả mạo; chỉ dùng link explorer trong hồ sơ).
- **Không ký (Sign) bất cứ giao dịch hay thông điệp nào**, không nhập seed phrase. Dùng trình duyệt hoặc hồ sơ trình duyệt (profile) không cài ví (MetaMask, Phantom) (sửa 03/12 theo review).
- Gán theo thông tin có thể thấy **tại thời điểm của ca**; chuyện xảy ra sau (token sập) chỉ ghi chú, không là bằng chứng duy nhất cho một sự kiện sớm hơn. Tab Holders và số dư ví trên explorer là trạng thái **hôm nay**: holder tại cutoff lấy từ hồ sơ; explorer chỉ dùng để xem nhãn công khai của địa chỉ và lịch sử giao dịch tới ngày của ca.
- Bạn không biết rule đã xác nhận hay bác ca nào, kể cả ca có câu hỏi `wash_trading`. Với mọi loại câu hỏi, đừng mặc định `legit` hay `clear`; gán theo bằng chứng (sửa 03/12 theo review).

---

## 5. Mẹo đọc explorer cho người mới

Giải thích 3 tầng các khái niệm cần thiết:

**Địa chỉ ví (address) / hash giao dịch (tx hash)**
- Trẻ 5 tuổi: địa chỉ là số nhà của một ví tiền; hash giao dịch là số hoá đơn của một lần chuyển tiền.
- Định nghĩa: địa chỉ là chuỗi định danh công khai của tài khoản trên blockchain (EVM bắt đầu `0x`, 42 ký tự; Solana là chuỗi base58 dài 32 đến 44 ký tự, **phân biệt hoa thường**, không đổi chữ). Hash là mã định danh duy nhất của một giao dịch.
- Đời thường: số nhà và số hoá đơn, ai cũng tra được trên "sổ cái chung".

**Pool thanh khoản (liquidity pool) / LP**
- Trẻ 5 tuổi: một cái hộp chứa hai loại đồng xu, ai muốn đổi thì bỏ loại này vào lấy loại kia ra.
- Định nghĩa: cặp dự trữ token và token quote (ETH/WETH/SOL/USDC) trên DEX; giá hình thành theo công thức x·y = k. Người góp vào hộp nhận "LP token" làm giấy nhận; rút LP là lấy tiền ra khỏi hộp. Pool Uniswap V3/V4 dùng NFT/sổ cái chung nên không có LP token.
- Đời thường: quầy đổi tiền ở chợ; chủ quầy rút hết tiền thì không ai đổi được nữa.

**Router**
- Trẻ 5 tuổi: bạn bán hàng đứng giữa giúp bạn đổi đồ.
- Định nghĩa: contract trung gian của DEX/aggregator thay mặt người dùng gọi pool; ví gọi giao dịch (`from`) có thể là bot hoặc router, người thật thường là ví **nhận token** (EVM) hoặc ví có số dư thay đổi (Solana).
- Đời thường: nhân viên giao hàng, không phải người mua thật.

**Địa chỉ burn** (ví dụ `0x000…0000`, `0x…dEaD`)
- Trẻ 5 tuổi: thùng rác không ai mở được.
- Định nghĩa: địa chỉ không ai có khoá; token gửi vào đó coi như bị huỷ. LP token gửi vào burn nghĩa là thanh khoản bị "khoá vĩnh viễn".
- Đời thường: ném chìa khoá két xuống biển.

**Creator / deployer**: ví tạo contract token. Xem trên trang token, thường ở mục "Creator" hoặc "Contract Creator". Solana: tạo mint, xem ở trang token/transaction đầu tiên.

**Nhận ra địa chỉ pool**: hồ sơ ghi pool; trong tab Holders pool thường có nhãn "Uniswap/Aerodrome/Raydium/PumpSwap…" và chiếm phần lớn token. **Pool V4 là mã 66 ký tự, không có trang địa chỉ**: xem qua trang token và giao dịch.

**Tìm tab trên từng explorer**
- Etherscan/Basescan: trang token → tab *Transfers* (chuyển token), *Holders*, *Contract*; trang ví → *Transactions*, *Token Transfers (ERC-20)*. Giao dịch → *Logs* thấy sự kiện Swap, Mint, Burn.
- Solscan: trang token → *Holders*, *Transfers*, *DeFi Activities*; trang ví → *Transfers*, *DeFi Activities*. Ví trả phí không chắc là người giao dịch: xem **số dư trước/sau** (Balance change) ở trang giao dịch.
- GeckoTerminal (hồ sơ không có link; tự tìm bằng địa chỉ pool): xem biểu đồ, tab *Transactions*; lịch sử xa có thể không còn, đừng suy diễn khi không thấy.
- Nhảy tới một ngày cũ và tìm giao dịch đầu tiên của ví: đường bấm chính xác chưa được thử (người phân tích sẽ thử trên token ngoài mẫu rồi bổ sung vào đây). Tạm thời: ở tab giao dịch của ví, sắp xếp từ cũ đến mới (hoặc đi tới trang cuối) để thấy giao dịch sớm nhất.

**Mẹo nhận diện bot/market maker**: ví giao dịch hàng chục token khác nhau, rất nhiều giao dịch, mua bán cùng tx hoặc khối liền kề giữa hai pool (arbitrage) thường là bot hợp lệ (`possible` hoặc `legit`, không phải `clear` chỉ vì cân bằng mua/bán cao).

**Thuật ngữ thêm** (sửa 03/12 theo review; mỗi dòng: trẻ 5 tuổi → học thuật → đời thường)

- **Cutoff / cửa sổ của ca**: ngày chốt thông tin và khoảng ngày hồ sơ quan sát. Như "ngày chụp ảnh lớp" → mốc thời gian mà mọi số liệu trong hồ sơ dừng ở đó (swap chỉ tới cutoff) → như đóng sổ cuối ngày.
- **Nến (candle) / volume**: một ô giá của một ngày hoặc một giờ (mở, cao, thấp, đóng) và tổng tiền đã đổi trong ô đó. Như "hôm nay quán bán được bao nhiêu tiền".
- **Swap / log**: một lần đổi token này lấy token kia; log là dòng ghi lại sự kiện đó trên chuỗi. Một giao dịch có thể có nhiều log. Như một dòng trong sổ bán hàng.
- **V2/V3/V4, hook**: các đời hợp đồng pool của Uniswap; V4 thêm "hook" (mã tuỳ biến gắn vào pool) nên một giao dịch có thể có nhiều log Swap. Như các đời máy tính tiền, đời mới có thêm tính năng gắn thêm.
- **Market maker / bot arbitrage**: người hoặc bot đặt giá mua bán liên tục để chợ luôn có người đổi; arbitrage là mua chỗ rẻ bán chỗ đắt cùng lúc. Như người buôn chênh lệch giá giữa hai quầy.
- **CEX / niêm yết**: sàn tập trung (Binance, Coinbase…); được niêm yết là sàn cho token đó bán chính thức. Như sản phẩm được siêu thị lớn nhận bán.
- **Khoá LP (locker)**: hợp đồng giữ LP token đến một ngày định sẵn, creator không rút được. Như gửi chìa két cho người giữ, hẹn tháng sau mới lấy.
- **pump.fun / PumpSwap**: nền tảng Solana tạo token nhanh (pump.fun) và sàn nơi token "tốt nghiệp" sang giao dịch (PumpSwap). Như quầy bán thử rồi chuyển lên cửa hàng chính.
- **Supply / raw / decimals / `amount0`, `amount1`**: tổng lượng token; "raw" là số nguyên chưa chia cho 10^decimals (số chữ số thập phân của token); `amount0/amount1` là lượng của hai token trong cặp pool (token0, token1; cột nào là token meme, cột nào là WETH/SOL phải xem thứ tự cặp trên explorer). Như đếm tiền bằng xu thay vì bằng đồng.
- **`exact` / `approx` / `reconstructed` / `reject`** (độ tin cậy dữ liệu holder/thanh khoản dựng lại): exact = khớp tổng cung; approx = lệch rất nhỏ; reconstructed = dựng lại từ log đã thu; reject = không đạt kiểm tra nên hồ sơ không dùng. **`exact_signer`** = ví ký giao dịch khớp với ví có số dư đổi.
- **`actor` của sự kiện thanh khoản**: ví gọi giao dịch, thường là router (hợp đồng trung gian), chưa chắc là người góp vốn thật. Xem ví nhận LP/token.
- **Số lần mint LP** và **số sự kiện mint** trong hồ sơ có thể khác nhau (đếm theo giao dịch hay theo log; một giao dịch có thể sinh nhiều sự kiện). Không phải lỗi; không suy diễn từ chênh lệch này.

**"Burn" có 3 nghĩa trái chiều:**
1. **Sự kiện Burn của pool** = rút thanh khoản ra khỏi pool; cần chú ý (ai rút, khi nào).
2. **Địa chỉ burn** = ví không ai có khoá.
3. **LP gửi vào địa chỉ burn** = thanh khoản bị khoá vĩnh viễn; là giải thích hợp lệ.
Trong hồ sơ: "burn 0" nghĩa là chưa ai rút thanh khoản; "phần LP của địa chỉ burn 100%" nghĩa là LP đã khoá.

**Nên tránh**: bấm "Approve", "Connect", mở file đính kèm, hoặc tin lời mô tả của token. Chỉ đọc số liệu.

---

## 6. Lịch và quy trình hai lượt

Lịch (sửa 03/12 theo review): dòng lịch PLAN Mục 8 ghi **10–17/12**; nhóm **bắt đầu sớm từ 07/12**. Lượt 1 xong **13/12**, gán lại **16/12** (≥ 3 ngày sau), ✋ **17/12**.

### 6.1 Lịch đề xuất (mỗi người 51 ca, ước lượng 15–20 phút/ca)

| Ngày | Việc | Số ca | Thời gian ước lượng |
|---|---|---:|---|
| 07/12 | Đọc codebook + file này; làm chung 2 ca làm nóng `validation/warmup/` (ngoài mẫu, không tính kappa), đo thời gian thật | 2 | 1 giờ |
| 08/12 đến 12/12 | Gán lượt 1 | 8 mỗi ngày (40 ca) | 2 đến 2,5 giờ mỗi ngày |
| 13/12 | Gán nốt, rà lại ghi chú, nộp file (lượt 1 xong) | 9 | 2 đến 3 giờ |
| 14–15/12 | Nghỉ / **dự phòng** (ca khó, ca trễ) | 0 đến vài ca | linh hoạt |
| 16/12 | Gán lại ~10 ca (file `relabel`) | 10 | 2 giờ |
| 16–17/12 | Họp thống nhất ca chung bất đồng; ✋ 17/12 | | 2 giờ |

Lượt 1 khoảng **13–17 giờ mỗi người** (ước lượng, đo lại sau ngày đầu). Chia nhỏ vì mắt mệt thì gán sẽ cẩu thả; ca khó (không có swap, kiểm creator/LP kỹ) có thể lâu hơn; trần 20 phút/ca. Làm theo thứ tự dòng trong file là được; nếu làm theo thứ tự các ca "cùng loại câu hỏi" liên tiếp thì nhớ đặt lại tiêu chí cho từng ca, đừng mang nhãn của ca trước sang.

### 6.2 Quy tắc độc lập

- **Không bàn từng ca, không so nhãn, không so ghi chú** với người kia cho tới khi **cả hai đã nộp xong lượt 1**. Kể cả hỏi "ca này khó không?". Bạn không biết ca nào là ca chung (file không nói), nên đừng hỏi về `sample_id`.
- Được bàn **cách hiểu chung của codebook** (ví dụ "thế nào là bằng chứng độc lập") trước khi gán, nhưng không nêu ví dụ từ ca thật.
- Gặp tiêu chí mơ hồ: ghi vào một file riêng (ví dụ `thac_mac.txt`, ngoài `validation/`) để mang ra họp, không sửa codebook giữa chừng.

### 6.3 Nộp lượt 1

1. Xuất lại CSV UTF-8 (Mục 2.3), **lưu đúng tên** `validation/blind_annotatorN.csv`.
2. Kiểm tra nhanh: mọi dòng có `label_annotatorN` hợp lệ; mọi ca `clear`/`possible` có ghi chú bằng chứng.
3. Báo người phân tích/agent "xong lượt 1 ngày DD/MM". Đợi cả hai xong, agent sẽ sinh `validation/relabel_annotator1.csv` và `relabel_annotator2.csv` (khoảng 20% số ca của mỗi người, ~10 ca). Bạn **không biết trước** ca nào sẽ được gán lại.
4. Từ lúc nộp: **không sửa nhãn lượt 1** nữa. Nhãn lượt 1 mà sửa để kappa đẹp là gian dối dữ liệu; sai thì để đó, ghi vào họp.

### 6.4 Gán lại (relabel), sau ≥ 3 ngày

- Mở `validation/relabel_annotatorN.csv` (chỉ có câu hỏi, dữ kiện, link, hồ sơ; **không có** nhãn cũ). Điền `label_relabel_annotatorN` và `note_relabel_annotatorN`.
- **Không mở lại** nhãn/ghi chú lượt 1. Gán như ca mới. Mục đích là đo tính nhất quán của chính bạn, không phải sửa sai.
- Cách nhau **ít nhất 3 ngày** từ lúc nộp lượt 1. Ví dụ nộp 13/12 thì gán lại từ 16/12; nếu muốn kịp ✋ 17/12, gán lại ngày 16/12 và họp 16 đến 17/12.

### 6.5 Họp thống nhất (consensus) ca chung lệch nhãn

Thứ tự (sửa 03/12 theo review): lượt 1 → gán lại (≥ 3 ngày) → **rồi mới họp**. Chỉ họp **sau khi cả hai đã nộp file gán lại**; họp trước thì lượt gán lại không còn đo được tính nhất quán.
1. Agent (người phân tích) chạy kappa (Mục 7) và chỉ đưa danh sách `sample_id` ca chung bất đồng, không kèm tầng hay điểm.
2. Hai bạn mở từng ca bất đồng, **trao đổi bằng chứng** (không ai đè), thống nhất nhãn.
3. Ghi vào `validation/consensus.csv` với cột `sample_id,label_consensus,note_consensus`. Ca không thống nhất được: **để trống**, sẽ báo trong phần hạn chế của báo cáo.
4. Ca chung hai người **đã trùng nhãn** thì không cần họp. Nhãn lượt 1 của mỗi người giữ nguyên.
5. Nếu kappa 4 nhãn < 0,4: họp xem tiêu chí nào hiểu khác nhau, ghi làm rõ vào codebook Mục 10 (có ngày); cả hai gán lại các ca bất đồng bằng tiêu chí mới. Nhãn lượt 1 vẫn giữ để báo kappa lượt 1.

---

## 7. Tính kappa và cách hiểu

Người phân tích chạy (từ thư mục gốc repo):

```
.venv/bin/python scripts/compute_kappa.py \
    --labels1 validation/blind_annotator1.csv --labels2 validation/blind_annotator2.csv \
    [--relabel1 validation/relabel_annotator1.csv --relabel2 validation/relabel_annotator2.csv] \
    [--consensus validation/consensus.csv]
```

Kết quả ghi ở `validation/kappa_report.md` (kappa 4 nhãn và nhị phân **chỉ trên ca chung**, bảng chéo, ca bất đồng, nhất quán khi gán lại, precision từng indicator). Script cần `validation/sample.csv`: người phân tích chạy, người gán không mở file đó.

**Cohen's kappa:**
- Trẻ 5 tuổi: hai bạn chấm cùng bài; kappa cho biết hai bạn trùng nhau nhiều hơn "đoán bừa" bao nhiêu.
- Định nghĩa: κ = (p_o − p_e) / (1 − p_e). p_o là tỷ lệ hai người cùng nhãn; p_e là tỷ lệ trùng kỳ vọng nếu mỗi người gán ngẫu nhiên theo tần suất nhãn của chính mình. κ = 1: trùng hoàn toàn; 0: như đoán; < 0: tệ hơn đoán.
- Đời thường: hai thầy chấm cùng một chồng bài; nếu 90% bài đều "đạt" thì hai thầy trùng 90% cũng chưa chắc giỏi, kappa trừ phần trùng do ngẫu nhiên.

**Mốc đọc (tham khảo):** < 0,4 yếu (cần họp làm rõ tiêu chí); 0,4 đến 0,6 trung bình; 0,6 đến 0,8 đáng kể; > 0,8 gần hoàn hảo. Không có ngưỡng "đạt" trong PLAN: báo số thật kèm số ca. Chỉ 29 ca chung nên kappa dao động nhiều; nhãn mất cân bằng (ví dụ phần lớn `legit`) cũng làm kappa thấp dù trùng nhiều.

---

## 8. Checklist cuối

Trước khi nộp lượt 1:
- [ ] Đã sao lưu file gốc trước khi gán.
- [ ] Số dòng file của mình đúng (kỳ vọng 51; nếu khác đã báo).
- [ ] Mọi dòng có `annotatorN` và `label_annotatorN` ∈ {`clear`, `possible`, `legit`, `unclear`}, viết thường.
- [ ] Mọi ca `clear`/`possible` có ghi chú nêu bằng chứng hành vi cụ thể (ví/tx/ngày).
- [ ] Mọi ca `unclear` nói rõ vì sao thiếu dữ liệu.
- [ ] Mọi ca `legit` nêu giải thích hợp lệ hoặc mục checklist đã xem.
- [ ] Ca `general_review` đã làm mục 1, 2, 3, 5, 6.
- [ ] Không có từ "lừa đảo", tên/danh tính người thật, hay link mạng xã hội cá nhân trong ghi chú.
- [ ] Không đổi tên cột, không xoá/thêm dòng, `sample_id` còn nguyên.
- [ ] CSV xuất ở UTF-8; mở lại thấy tiếng Việt và địa chỉ đúng.
- [ ] File lưu đúng tên `validation/blind_annotatorN.csv`.
- [ ] Chưa bàn nhãn của ca nào với người kia.
- [ ] Chưa mở các file ở Mục 2.2.

Sau đó:
- [ ] Đã báo người phân tích "xong lượt 1" kèm ngày.
- [ ] Gán lại ≥ 3 ngày sau, không xem nhãn cũ.
- [ ] Sau khi cả hai nộp file gán lại: họp consensus, điền `consensus.csv`.

---

## 9. Lỗi thường gặp

| Lỗi | Hậu quả / cách tránh |
|---|---|
| Mở `sample.csv` hay `ANALYST_NOTES.md` "chỉ xem thử" | Mất tính mù; báo ngay, ca bị ảnh hưởng có thể phải loại |
| Excel làm hỏng địa chỉ/tx hash dài, chữ tiếng Việt | Dùng Google Sheets/LibreOffice, xuất UTF-8 |
| Gõ nhãn tiếng Việt, viết hoa, thừa dấu cách (`Clear `) | Chỉ dùng mã tiếng Anh viết thường |
| Gán `clear` chỉ vì giá tăng mạnh/volume nhảy | Cần bằng chứng hành vi (a)–(d); không ghi được thì `legit` |
| Coi cân bằng mua/bán cao là wash trading | Market maker/bot hợp lệ cũng vậy; xem ví có phải ví chuyên token này, mới tạo, cùng nguồn vốn |
| Dùng `unclear` cho "lưỡng lự" | Lưỡng lự thì chọn `possible`; `unclear` = thiếu dữ liệu |
| Suy diễn phần hồ sơ ghi "không có" | Tự xem explorer; chỉ `unclear` nếu mục then chốt thật sự không xem được |
| Ví gọi giao dịch (EVM) là router/bot nhưng tưởng là người mua | Xem ví nhận token; Solana xem số dư trước/sau |
| Đổi chữ hoa thường địa chỉ Solana | Địa chỉ Solana phân biệt hoa thường, copy nguyên |
| Pool V4 tìm trang địa chỉ không ra | Bình thường (mã 66 ký tự); xem qua token và giao dịch |
| Bàn ca với bạn trước khi cả hai xong | Phá độc lập, kappa vô nghĩa |
| Sửa nhãn lượt 1 sau khi biết nhãn bạn kia | Không được; ghi vào cuộc họp consensus |
| Không có link giao dịch trong ca | Ca nằm ngoài cửa sổ swap đã thu; dùng trang token/pool |
| Nhấp link lạ, "Connect wallet", Write Contract | Không bao giờ; chỉ đọc |
| Dồn 51 ca vào 1 đến 2 ngày | Gán cẩu thả, ghi chú sơ sài; theo lịch Mục 6.1 |
