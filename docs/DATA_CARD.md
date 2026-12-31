# Data card: tập dữ liệu token mới trên Base, Ethereum và Solana

Tài liệu này mô tả nguồn gốc, cách chọn mẫu, độ phủ và giới hạn của tập dữ liệu dùng trong đồ án NT547. Thiết kế nghiên cứu, chỉ báo và nhãn được định nghĩa ở [METHODOLOGY.md](METHODOLOGY.md); đặc trưng ở [FEATURES.md](FEATURES.md); bản trình bày đầy đủ ở [báo cáo](../report/paper.pdf).

## Mục lục

1. [Tóm tắt](#1-tóm-tắt)
2. [Mục đích và phạm vi sử dụng](#2-mục-đích-và-phạm-vi-sử-dụng)
3. [Nguồn dữ liệu](#3-nguồn-dữ-liệu)
4. [Phát hiện pool](#4-phát-hiện-pool)
5. [Sàng lọc, cutoff và sàn hoạt động](#5-sàng-lọc-cutoff-và-sàn-hoạt-động)
6. [Nhóm mẫu A, B và C](#6-nhóm-mẫu-a-b-và-c)
7. [Dữ liệu thu cho mỗi token](#7-dữ-liệu-thu-cho-mỗi-token)
8. [Độ phủ thực tế](#8-độ-phủ-thực-tế)
9. [Thiên lệch và giới hạn](#9-thiên-lệch-và-giới-hạn)
10. [Lưu trữ, tái lập và đạo đức](#10-lưu-trữ-tái-lập-và-đạo-đức)

## 1. Tóm tắt

| Mục | Giá trị |
|---|---|
| Đơn vị quan sát | Pool của token mới; mỗi token giữ đúng một pool |
| Chuỗi | Base, Ethereum, Solana |
| Token mới (nhóm A + B) | 264: nhóm A 44, nhóm B 220; Base 31, Ethereum 78, Solana 155 |
| Token tham chiếu (nhóm C) | 47 |
| Tập phát triển / tập test | 171 (train 123 + validation 48) / 93 token mới |
| Cutoff (năm 2026, UTC) | Train 09/06–13/07; validation 13/08–30/08; test 30/09–23/10 |
| Cửa sổ nhãn | 30 ngày sau cutoff, muộn nhất đến 22/11/2026 |
| Thời gian thu dữ liệu | Tháng 11 và tháng 12/2026 |
| Seed chọn mẫu | 20261112 |

"Meme coin" là bối cảnh của đề tài. Bản ghi tạo pool không cho biết token có thuộc một cộng đồng meme hay không, nên nhóm A và B được chọn bằng tiêu chí gián tiếp và được gọi chính xác là *token mới*. Chỉ nhóm C dựa trên danh mục meme của CoinGecko.

## 2. Mục đích và phạm vi sử dụng

Tập dữ liệu được lập để:

- tái lập hai chỉ báo thao túng, wash trading và liquidity-pool price inflation (LPI), trên một giai đoạn mới;
- kiểm tra xem thông tin có sẵn tại cutoff có xếp hạng được các token sụp giá (collapse) trong 30 ngày sau hay không.

Tập dữ liệu **không** phù hợp để:

- kết luận về ý định của một token, một địa chỉ hay một người;
- suy ra tỷ lệ sụp giá hoặc tỷ lệ thao túng của toàn thị trường (xem [Mục 9](#9-thiên-lệch-và-giới-hạn));
- ra quyết định đầu tư.

## 3. Nguồn dữ liệu

Mọi nguồn đều công khai và chỉ được đọc. Danh mục tài liệu chính thức nằm ở [METHODOLOGY.md, Mục 10](METHODOLOGY.md#10-tài-liệu-tham-khảo).

| Loại dữ liệu | Ethereum | Base | Solana |
|---|---|---|---|
| Phát hiện pool | Log tạo pool của factory, qua Blockscout | Log tạo pool của factory, qua dRPC | Giao dịch migrate từ pump.fun sang PumpSwap, qua Helius |
| Tuổi hợp đồng token | Blockscout | Blockscout, dRPC (`eth_getCode`) | Không áp dụng |
| Nến ngày và nến giờ (OHLCV) | GeckoTerminal, CoinGecko | GeckoTerminal, CoinGecko | GeckoTerminal, CoinGecko |
| Swap | Log `Swap` | Log `Swap` | Chênh lệch số dư kho của pool trong từng giao dịch, qua Helius |
| Người nắm giữ (holder) | Dựng lại từ log `Transfer` | Dựng lại từ log `Transfer` | Lịch sử giao dịch qua Helius và Solana Tracker |
| Nhóm tham chiếu C | Danh mục meme, vốn hoá: CoinGecko | như Ethereum | như Ethereum |

Artifact công khai của bài gốc ([Zenodo, 10.5281/zenodo.17830943](https://doi.org/10.5281/zenodo.17830943)) chỉ dùng để làm rõ công thức và so sánh mô tả. Token trong artifact không vào mẫu, và repo này không chứa bản sao của artifact.

**Giới hạn của dịch vụ, theo ngày kiểm tra.** Các giá trị này có thể đã thay đổi; cấu hình thực dùng nằm ở [`configs/chains.yaml`](../configs/chains.yaml).

| Dịch vụ | Giới hạn quan sát được | Ngày kiểm tra |
|---|---|---|
| GeckoTerminal (không key) | Lịch sử 180 ngày; ổn định ở khoảng 10 yêu cầu/phút | 06/11 và 13/11/2026 |
| CoinGecko (key Demo) | 100 yêu cầu/phút, 10.000 credit/tháng | 04/12/2026 |
| dRPC (Base) | Tối đa 100 block cho một lần `eth_getLogs` | 12/11/2026 |
| Blockscout | Tối đa 1.000 dòng log cho một yêu cầu | 12/11 và 18/11/2026 |

Giới hạn 180 ngày của dịch vụ giá là ràng buộc chính đối với cửa sổ nghiên cứu: nến sớm nhất cần dùng là ngày 26/05/2026.

**Không dùng làm đặc trưng quá khứ.** Các dịch vụ chỉ trả trạng thái *hiện tại* (cờ bảo mật token, danh sách holder hiện tại, thanh khoản hiện tại) phản ánh cả những gì xảy ra sau cutoff, nên không được dùng cho nhóm A và B.

## 4. Phát hiện pool

Mẫu được lập từ **bản ghi tạo pool**, không từ danh sách token đang giao dịch. Danh sách đang giao dịch sẽ bỏ sót đúng những token đã sụp (thiên lệch sống sót, survivorship bias).

| Chuỗi | Sự kiện được đọc | Ngày được quét |
|---|---|---|
| Ethereum | Uniswap V2 `PairCreated`, V3 `PoolCreated`, V4 `Initialize` | Mọi ngày trong ba khoảng ngày tạo |
| Base | Uniswap V2, V3, V4 và Aerodrome classic | 20 ngày chọn ngẫu nhiên có seed: 9 train, 5 validation, 6 test |
| Solana | `Migrate` / `MigrateV2` của pump.fun kèm lệnh tạo pool PumpSwap | Mọi ngày trong ba khoảng ngày tạo |

- **Khoảng ngày tạo.** Cutoff đến sớm nhất bảy ngày sau ngày tạo pool. Mỗi tập vì thế chỉ cần các pool tạo từ 14 ngày trước ngày cutoff đầu tiên (đã gồm bảy ngày đệm cho token giao dịch thưa) đến bảy ngày trước ngày cutoff cuối: 26/05–06/07, 30/07–23/08 và 16/09–16/10/2026.
- **Vì sao Base chỉ có 20 ngày.** Giới hạn 100 block mỗi yêu cầu khiến việc quét mọi ngày vượt hạn mức.
- **Tài sản quote.** Chỉ giữ pool có đúng một phía là WETH/ETH (Ethereum, Base) hoặc WSOL (Solana). Pool chỉ ghép với stablecoin bị bỏ.
- **Uniswap V4.** Mọi pool dùng chung một hợp đồng, nên khoá định danh là PoolId 32 byte thay cho địa chỉ pool.

## 5. Sàng lọc, cutoff và sàn hoạt động

### 5.1 Phễu chọn mẫu

| Bước | Base | Ethereum | Solana |
|---|---:|---:|---:|
| Pool phát hiện được | 58.890 | 40.151 | 74.094 |
| — số token duy nhất tương ứng | 55.729 | 36.341 | 74.094 |
| Token đã sàng lọc | 30.259 | 10.638 | 10.000 |
| — trong đó được xin nến ngày | 388 | 1.758 | 9.777 |
| Có cutoff trong một giai đoạn nghiên cứu | 281 | 224 | 2.836 |
| Đạt sàn hoạt động (đủ điều kiện) | 31 | 78 | 878 |
| **Được chọn** | **31** | **78** | **155** |
| Thuộc tập phát triển | 26 | 41 | 104 |
| — có swap dùng được | 26 | 40 | 104 |

### 5.2 Các bước sàng lọc

1. **Xáo có seed.** Số ứng viên vượt khả năng kiểm tra, nên chúng được xử lý theo một thứ tự ngẫu nhiên cố định, đến một trần cho mỗi chuỗi. Mỗi token giữ **pool gặp trước** trong thứ tự này, không nhất thiết là pool có thanh khoản lớn nhất.
2. **Lọc tuổi hợp đồng (Base, Ethereum).** Hợp đồng token phải được tạo không sớm hơn bảy ngày trước ngày tạo pool. Bước này loại token cũ vừa mở thêm pool, và chỉ dùng thông tin đã có lúc tạo pool. Trên Solana, tiêu chí là việc migrate từ pump.fun.
3. **Lọc bằng log Swap (Base, Ethereum).** Pool chắc chắn có dưới bảy ngày giao dịch bị loại trước khi gọi dịch vụ giá. Pool bị loại vẫn tính vào trần, nên bước này tiết kiệm yêu cầu mà không đổi thứ tự chọn.
4. **Xin nến ngày.** Chỉ các token còn lại cần gọi dịch vụ giá. Trên Solana, 223 trong 10.000 token không được xin nến vì pool tạo trước ngày 10/06/2026, sát đầu giới hạn 180 ngày lịch sử.

**Trần sàng lọc.** Trần ban đầu là 5.000 token cho mỗi chuỗi. Khi quá ít token đủ điều kiện, trần được nâng lên 30.000 (Base), 10.000 (Ethereum) và 10.000 (Solana), luôn đi tiếp trong cùng thứ tự xáo. Số đã sàng lọc trên Base và Ethereum cao hơn trần (259 và 638 token) vì token không xác nhận được là mới ở bước lọc tuổi hợp đồng không tính vào trần.

### 5.3 Cutoff

Một *ngày giao dịch* là ngày UTC **sau** ngày tạo pool, có giá đóng cửa dương và volume dương. Cutoff là lúc đóng cửa của ngày giao dịch thứ bảy.

- Ngày tạo pool không được đếm vào bảy ngày vì chỉ là một phần của ngày. Nến của nó vẫn được giữ, và vẫn làm mốc so sánh cho ngày kế tiếp trong bộ sàng lọc của hai chỉ báo.
- Ngày không có nến không được đếm. Vì vậy 21 trong 264 token có cutoff muộn hơn bảy ngày lịch sau ngày tạo pool, tối đa 15 ngày.
- 1.026 token đã sàng lọc có cutoff rơi vào hai khoảng đệm giữa các tập và bị loại (Base 68, Ethereum 52, Solana 906).

Chọn bảy ngày vì đặc trưng dùng cửa sổ bảy ngày. Cutoff sớm hơn làm cửa sổ không đủ; cutoff muộn hơn loại thêm các token biến mất sớm.

### 5.4 Sàn hoạt động

Token chỉ đủ điều kiện khi volume trung bình trong bảy ngày lịch kết thúc ở cutoff đạt ít nhất **1.000 USD/ngày**; ngày không có nến tính là 0. Trong lần thử ban đầu trên Solana, đa số ứng viên đã mất ít nhất 80% giá trị trước cutoff, nên nếu không có sàn thì nhãn sẽ mô tả các token vốn đã ngừng hoạt động.

Độ nhạy của sàn, tính trên token đã sàng lọc của cả ba tập:

| Sàn volume trung bình | Số token đạt |
|---|---:|
| 100 USD/ngày | 1.543 |
| **1.000 USD/ngày (dùng trong đồ án)** | **987** |
| 10.000 USD/ngày | 536 |

Sàn này có hệ quả cho RQ1: phần lớn ngày LPI được xác minh trong artifact gốc có volume dưới 1.000 USD, tức nằm ngoài vùng mà mẫu này nhận vào ([METHODOLOGY.md, Mục 5](METHODOLOGY.md#5-kết-quả-chỉ-báo-và-độ-nhạy)).

## 6. Nhóm mẫu A, B và C

### 6.1 Token mới: nhóm A và B

Nhóm B được lấp **trước**. Theo thứ tự xáo, mỗi token đủ điều kiện vào nhóm B, không xét mức tăng giá, cho đến khi đủ hạn mức của chuỗi và của tập. Khi hạn mức B đã đủ, các token sau đó mới vào nhóm A nếu

$$\frac{P_{\text{cutoff}}}{P_{\text{ngày giao dịch đầu tiên}}} \ge 2,$$

cũng đến một hạn mức. Việc xếp nhóm chỉ dùng nến không muộn hơn cutoff. Hạn mức khởi đầu là 40 token cho mỗi nhóm trên mỗi chuỗi, chia theo số ngày cutoff của ba tập (18 / 9 / 13).

| Chuỗi | Nhóm | Train | Validation | Test | Tổng |
|---|---|---:|---:|---:|---:|
| Base | A | 0 | 0 | 0 | 0 |
| Base | B | 22 | 4 | 5 | 31 |
| Ethereum | A | 4 | 0 | 4 | 8 |
| Ethereum | B | 29 | 8 | 33 | 70 |
| Solana | A | 14 | 9 | 13 | 36 |
| Solana | B | 54 | 27 | 38 | 119 |
| **Tổng** | | **123** | **48** | **93** | **264** |

Nhóm A được lấy riêng vì bài gốc nghiên cứu token tăng giá mạnh. Vì B không xét mức tăng, một số token nhóm B cũng đã tăng gấp đôi. Nhóm A là một lớp lấy mẫu, **không phải** nhãn rủi ro.

### 6.2 Mở rộng mẫu

Mẫu được mở rộng một lần trong quá trình nghiên cứu. Sau lần chạy validation đầu tiên trên 186 token, 114 token đủ điều kiện kế tiếp được thêm vào nhóm B theo thứ tự xáo sẵn có, nhằm đạt mục tiêu 300 token. Sàng lọc thêm trên Solana cho thêm 11 token nhóm A, đưa tổng lên 311 token.

Vì việc mở rộng diễn ra sau khi đã xem kết quả validation, mọi so sánh trên validation được coi là thăm dò. Kết luận dựa trên tập test, vốn chỉ được mở sau khi đã đóng băng giao thức ([TEST_PROTOCOL.md](TEST_PROTOCOL.md)).

### 6.3 Token tham chiếu: nhóm C

Nhóm C đo tần suất hệ thống học từ token mới phát cảnh báo trên token lâu đời. Nhóm này không dùng để huấn luyện và không vào chỉ số chính.

| Tiêu chí | Ngưỡng |
|---|---|
| Danh mục | Thuộc danh mục meme của CoinGecko cho chuỗi tương ứng |
| Vốn hoá lúc thu | ≥ 1.000.000 USD |
| Pool | Tạo không muộn hơn 26/05/2026; là pool có thanh khoản lớn nhất lúc thu trong số pool đạt điều kiện này |
| Độ phủ nến ngày đến cutoff | ≥ 95% |
| Volume trung bình bảy ngày đến cutoff | ≥ 5.000 USD/ngày |
| Thanh khoản lúc thu | ≥ 50.000 USD |

Mục tiêu là 20 token cho mỗi chuỗi. Kết quả là 47: Ethereum 20, Solana 20, Base 7. Theo tập: train 23, validation 10, test 14; chỉ 33 token của giai đoạn phát triển được chấm điểm. Mỗi token C được gán ngẫu nhiên một cutoff trong ba tập.

Vốn hoá và thanh khoản chỉ biết được tại thời điểm thu, tức **sau** cutoff. Đó là lý do không được huấn luyện trên nhóm C, và cũng là lý do nhóm này không đại diện cho "token hợp lệ" nói chung.

## 7. Dữ liệu thu cho mỗi token

Schema quan hệ nằm ở [schema.sql](schema.sql).

### 7.1 Nến giá và volume

Đợt đầu thu nến ngày đến hết 11/11/2026. Cửa sổ nhãn của 34 token test kéo dài quá ngày đó, nên một đợt thứ hai thu ngày 12–22/11 trước khi đóng băng giao thức. Nơi hai đợt chồng nhau, đợt đầu được ưu tiên. Đợt hai bổ sung nến cho 24 trong 34 token; các chỗ trống còn lại được giữ nguyên, không điền. Không nhãn train hay validation nào thay đổi.

Thiếu nến **không** được coi là volume 0, trừ khi tính sàn hoạt động.

### 7.2 Swap

Swap được thu cho bảy ngày UTC kết thúc ở cutoff, đọc **lùi từ cutoff**, tối đa 50.000 swap cho mỗi pool. Khi chạm trần, phần bị mất là những ngày sớm nhất, không phải những ngày sát cutoff.

| | Base, Ethereum | Solana |
|---|---|---|
| Lượng và chiều | Giải mã log `Swap` | Chênh lệch số dư kho token và kho quote của pool |
| Địa chỉ giao dịch | Người gửi giao dịch (`tx.from`) | Ví ký có biến động token khớp với kho; nếu không có thì ví trả phí, và dòng được đánh dấu là giả định |
| Không giải mã được | Bỏ, không đoán; pool bị loại nếu quá 5% log bị bỏ | Giao dịch thất bại hoặc không phải swap đơn bị bỏ |

Lượng swap được tính theo tài sản quote của pool, không quy đổi sang USD. "Địa chỉ" không phải là người: nó có thể là router hoặc bot, và một người có thể dùng nhiều địa chỉ.

### 7.3 Holder, thanh khoản và người tạo token

- **Holder (Base, Ethereum).** Số dư tại cutoff bằng tổng `Transfer` vào trừ tổng `Transfer` ra từ lúc token ra đời. Kết quả được đối chiếu với `totalSupply` và `balanceOf` trên chuỗi tại block cutoff, cho tối đa 150 holder lớn nhất. Bảng số dư chỉ được dùng khi phần lệch không quá 0,01% tổng cung; ngược lại, đặc trưng holder để trống.
- **Holder (Solana).** Dựng lại từ lịch sử giao dịch của token tính đến cutoff.
- **Thanh khoản.** Dự trữ phía quote lấy từ log `Sync` (V2), từ trạng thái sau swap (V3, V4) hoặc từ số dư kho (PumpSwap).
- **Người tạo token (creator).** Địa chỉ tạo hợp đồng hoặc mint, lịch sử tạo token và các lần chuyển, bán đến cutoff.

Loại pool trong mẫu: Ethereum có 34 pool V2, 3 V3 và 41 V4; Base có 9 V2, 2 V3 và 20 V4; Solana có 155 pool PumpSwap.

## 8. Độ phủ thực tế

### 8.1 Đặc trưng

| Nhóm đặc trưng | Tập phát triển (171 token) | Tập test (93 token) |
|---|---|---|
| Swap dùng được | 170 | 93 |
| Đặc trưng giao dịch đầy đủ | 166 | 90 |
| Holder | 140: Base 24/26, Ethereum 33/41, Solana 83/104 | 86 |
| Thanh khoản | 167 | 90 |

- Một token Ethereum không có swap dùng được vì khoảng một nửa log `Swap` không giải mã được.
- Bốn token Solana dừng thu trước đầu cửa sổ: hai ở trần 50.000 swap, hai ở giới hạn 300.000 giao dịch.
- Hai đặc trưng holder và bốn đặc trưng creator không có cho mọi token Solana. Cách xử lý giá trị thiếu nằm ở [MODEL.md](MODEL.md).

### 8.2 Nhãn

| Tập | Token | Có nhãn | Collapse | Có giá đủ 30 ngày sau cutoff |
|---|---:|---:|---:|---:|
| Train | 123 | 120 | 37 | 32 |
| Validation | 48 | 48 | 11 | 10 |
| Test | 93 | 92 | 12 | 16 |

Bốn token không có nhãn (ba train, một test; đều thuộc nhóm B trên Ethereum) không có nến nào sau cutoff. Chúng được giữ trong thống kê chỉ báo của RQ1 và bị loại khỏi chỉ số dự báo.

Số ngày có giá trung vị là 22 trên tập phát triển và 16 trên tập test. Trong 80 token âm của tập test, 65 token thiếu ít nhất một ngày và 14 token có nến ở tối đa 7 ngày. **Nhãn âm vì thế có nghĩa là "không quan sát thấy sụp giá", không phải "không sụp giá".** Một ngày trống có thể do không ai giao dịch hoặc do nguồn thiếu bản ghi, và dữ liệu không phân biệt được hai trường hợp.

## 9. Thiên lệch và giới hạn

| Vấn đề | Hệ quả khi đọc kết quả |
|---|---|
| Mẫu không phải mẫu ngẫu nhiên đơn của 987 token đủ điều kiện | Base và Ethereum lấy hết token đủ điều kiện (31 và 78), Solana chỉ 155/878. Trên Solana, 2 trong 119 token nhóm B đã tăng gấp đôi, so với 43 trong 878 token đủ điều kiện. Tỷ lệ tính trên mẫu không phải tỷ lệ thị trường. |
| Thành phần chuỗi lệch về Solana | Solana chiếm 36 trong 48 token validation và 51 trong 92 token test có nhãn. Số liệu theo chuỗi chỉ để mô tả. |
| Solana chỉ gồm token migrate từ pump.fun sang PumpSwap | Thiếu token từ nền tảng khác và token không đến được bước migrate. |
| Base chỉ quét 20 ngày | Không suy ra tổng số pool của Base. |
| Một pool cho mỗi token, là pool gặp trước | Bỏ sót giao dịch ở pool khác, kể cả pool lớn hơn. |
| Sàn hoạt động và yêu cầu bảy ngày giao dịch | Token sụp ngay sau khi ra mắt nằm ngoài mẫu. |
| Chưa xác minh token A/B là meme coin | Kết quả mô tả token mới được chọn bằng tiêu chí gián tiếp. |
| Trần thu swap | Lịch sử của các pool sôi động nhất bị cắt phần đầu. |
| Địa chỉ không phải là người | Router, bot và aggregator làm sai lệch số "người giao dịch". |
| Nhóm C chọn theo trạng thái hiện tại | Có thiên lệch sống sót; chỉ dùng để đo cảnh báo trên chính 33 token được chấm. |
| Volume USD do nguồn giá tính | Phương pháp quy đổi thuộc về nhà cung cấp. |

## 10. Lưu trữ, tái lập và đạo đức

**Lưu trữ.** Phản hồi gốc được ghi vào `data/raw/<ngày thu>/` và không bao giờ sửa; bảng trung gian và bảng cuối nằm ở `data/interim/` và `data/processed/`. Ba thư mục này **không** có trong repo và chỉ xuất hiện sau khi chạy pipeline. Mọi lời gọi API đi qua một lớp chung có cache, thử lại và giới hạn tốc độ ([`src/memecoin/collect/http.py`](../src/memecoin/collect/http.py)).

**Tái lập.** Thu lại hôm nay sẽ không cho đúng dữ liệu cũ, vì dịch vụ giá chỉ trả 180 ngày gần nhất và nhóm C phụ thuộc vào vốn hoá lúc thu. Tham số chọn mẫu nằm ở [`configs/split.yaml`](../configs/split.yaml), ngưỡng ở [`configs/thresholds.yaml`](../configs/thresholds.yaml).

**Đạo đức.** Nghiên cứu chỉ đọc bản ghi công khai: không giao dịch, không gửi giao dịch lên chuỗi, không tìm cách nối địa chỉ với danh tính ngoài đời. Kết quả được báo cáo ở mức tổng hợp. Một tín hiệu chỉ có nghĩa là mẫu hình *nhất quán với* thao túng; giao dịch hai chiều cũng có thể đến từ tạo lập thị trường (market making) hoặc kinh doanh chênh lệch giá (arbitrage).
