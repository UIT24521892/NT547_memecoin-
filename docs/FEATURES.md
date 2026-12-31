# Bảng feature của năm nhóm

Mô hình dùng 42 feature ứng viên, chia thành năm nhóm. Mỗi feature mô tả một token tại đúng một thời điểm gọi là **cutoff** và chỉ dùng dữ liệu có đến hết ngày cutoff. Danh sách chính thức nằm ở mục `risk_score.model_features` của [thresholds.yaml](../configs/thresholds.yaml); mã nguồn ở [src/memecoin/features/](../src/memecoin/features/).

| Nhóm | Tiền tố | Số feature | Mã nguồn |
|---|---|---:|---|
| Giá và khối lượng (price and volume) | `vp_` | 12 | `volume_price.py` |
| Hoạt động giao dịch (trading activity) | `tg_` | 10 | `trading_graph.py` |
| Tập trung sở hữu (holder concentration) | `hc_` | 8 | `holder.py`, `concentration.py`, `fresh_wallet.py` |
| Thanh khoản (liquidity) | `lq_` | 4 | `liquidity.py`, `reserves.py` |
| Hành vi người tạo token (creator behavior) | `cr_` | 8 | `creator.py` |
| **Tổng** | | **42** | |

Một ứng viên, `tg_n_lpi_event_days`, bằng 0 ở mọi token phát triển có dữ liệu nên bị loại khi học. Mô hình cuối dùng **41 feature** và 3 cờ thiếu nhóm (Mục 4).

Feature mô tả hành vi hoặc trạng thái. Giá trị cao không phải bằng chứng thao túng: ví dụ giao dịch hai chiều có thể đến từ market maker hoặc bot arbitrage.

## 1. Quy tắc thời điểm (as-of)

| Quy ước | Giá trị |
|---|---|
| Đơn vị quan sát | Một dòng cho mỗi (chuỗi, token), ứng với một cutoff duy nhất |
| Cutoff | Hết ngày giao dịch thứ bảy của pool, theo UTC |
| Dữ liệu được dùng | Thời điểm nằm trong ngày cutoff hoặc trước đó |
| Nhãn | Chỉ dùng dữ liệu trong (cutoff, cutoff + 30 ngày], không giao với khoảng của feature |
| Cửa sổ `W7` | 7 ngày lịch kết thúc ở cutoff, gồm cả ngày cutoff |
| Cửa sổ gần đây | 3 ngày trước cutoff |
| Ngày không có nến | Tính volume bằng 0 khi lấy trung bình theo cửa sổ; giá giữ mức đóng cửa gần nhất trước đó |
| Đơn vị lượng swap | Đồng đối ứng (quote) của pool, ví dụ WETH hoặc SOL |

Mỗi hàm feature lọc đầu vào theo cutoff rồi kiểm tra lại; gặp dòng muộn hơn cutoff thì báo lỗi rò rỉ (`LeakageError`). [test_no_leakage.py](../tests/test_no_leakage.py) thêm dữ liệu giả sau cutoff vào đầu vào và yêu cầu kết quả không đổi. Trạng thái hiện tại từ các dịch vụ như GoPlus hay DexScreener không được dùng làm feature, vì nó phản ánh thời điểm sau cutoff.

Các tham số như 7 ngày, 3 ngày, lệnh mua 100 USD là lựa chọn của đồ án, không lấy từ paper gốc. Chúng nằm ở mục `features` của `thresholds.yaml`.

## 2. Định nghĩa feature

Ký hiệu: `c` là cutoff, `close(x)` là giá đóng cửa của nến ngày gần nhất không muộn hơn `x`.

### 2.1 Giá và khối lượng (12)

Nguồn: nến ngày và nến giờ từ GeckoTerminal. As-of: chỉ nến có ngày ≤ `c`.

| Tên | Công thức | Vì sao đưa vào |
|---|---|---|
| `vp_ret_total` | close(c) / close(ngày giao dịch đầy đủ đầu tiên) − 1 | Mức tăng trước cutoff; cũng là baseline. Chỉ là bối cảnh |
| `vp_ret_3d` | close(c) / close(c − 3 ngày) − 1 | Đà giá gần cutoff |
| `vp_log_volume_7d` | log(1 + volume USD trung bình mỗi ngày trong `W7`) | Quy mô giao dịch |
| `vp_volume_change_max` | Lớn nhất của volume(t) / volume(t − 1) − 1 trên các cặp ngày liền nhau | Volume tăng vọt là một nửa bộ sàng lọc wash trading |
| `vp_volatility_1h_7d` | Độ lệch chuẩn của log return giữa hai nến giờ liền nhau trong `W7`; cần ít nhất 24 return | Mức giật của giá |
| `vp_max_drawdown` | Mức giảm sâu nhất từ đỉnh trước đó, theo giá đóng cửa ngày | Token đã mất giá trước cutoff |
| `vp_rsi_at_cutoff` | RSI Wilder trên nến giờ, chu kỳ 6 giờ, tại `c` | Trạng thái mua quá mức |
| `vp_amihud_7d` | Trung bình trong `W7` của \|return ngày\| / volume USD ngày | Giá đổi nhiều trên mỗi đô la nghĩa là thị trường mỏng |
| `vp_n_wash_screen_days` | Số ngày qua bộ sàng lọc wash: volume tăng > 500% và \|return\| < 5% | Pha 1 của chỉ báo wash trading |
| `vp_n_lpi_screen_days` | Số ngày qua bộ sàng lọc LPI: giá tăng > 100% và (volume tăng ≤ 20% hoặc volume < 1.000 USD) | Pha 1 của chỉ báo LPI |
| `vp_n_pump_dump_before` | Số đợt pump and dump phát hiện chỉ từ nến giờ ≤ `c` | Mẫu giá lặp lại trước cutoff |
| `vp_missing_day_share` | Số ngày không có nến / số ngày lịch từ nến đầu đến `c` | Mức ngắt quãng của giao dịch |

Riêng hai bộ sàng lọc wash và LPI giữ quy ước của chỉ báo: thiếu nến hôm trước thì bỏ qua phép so sánh, không coi là volume bằng 0.

### 2.2 Hoạt động giao dịch (10)

Nguồn: swap có địa chỉ ví của pool đã chọn. As-of: swap trong `W7`. Bộ thu đọc ngược từ cutoff, trần 50.000 swap mỗi pool. Nếu không đọc được tới đầu cửa sổ thì cả nhóm để trống, vì tỷ lệ tính trên một phần cửa sổ sẽ lệch về các ngày sát cutoff.

| Tên | Công thức | Vì sao đưa vào |
|---|---|---|
| `tg_n_traders_7d` | Số địa chỉ giao dịch khác nhau | Độ rộng người tham gia |
| `tg_traders_per_kusd` | Số địa chỉ / (volume USD theo nến ngày trong `W7` / 1.000) | Volume lớn mà ít địa chỉ là mẫu cần xem xét |
| `tg_buy_ratio_7d` | Lượng quote của lệnh mua / tổng lượng quote | Pha 2 của LPI dùng tỷ lệ mua |
| `tg_trader_hhi` | Tổng bình phương tỷ trọng volume của từng địa chỉ (HHI) | Mức tập trung volume |
| `tg_top1_volume_share` | Tỷ trọng volume của địa chỉ lớn nhất | Như trên |
| `tg_top5_volume_share` | Tỷ trọng volume của 5 địa chỉ lớn nhất | Như trên |
| `tg_two_sided_volume_share` | Tỷ trọng volume của địa chỉ vừa mua vừa bán trong cùng ngày UTC | Đại lượng của tiêu chí volume hai chiều (paper gọi là circular volume) |
| `tg_zero_risk_volume_share` | Tỷ trọng volume của địa chỉ có \|mua − bán\| / (mua + bán) ≤ 2% trong ngày | Đại lượng của tiêu chí mất cân bằng (zero-risk position) |
| `tg_n_wash_event_days` | Số ngày wash đã qua cả sàng lọc nến và kiểm tra swap | Tín hiệu đã xác minh |
| `tg_n_lpi_event_days` | Số ngày LPI đã qua cả hai pha | Tín hiệu đã xác minh; hằng số 0 trên tập phát triển nên bị loại |

Một swap trên sàn phi tập trung là giao dịch giữa ví và pool, không phải giữa hai ví. Nhóm này vì vậy đo quan hệ địa chỉ–ngày, không phải đồ thị chuyển tiền giữa các ví. Đồ án không tính chu trình chuyển token, thành phần liên thông mạnh (SCC) hay cụm cùng nguồn cấp vốn. Một địa chỉ cũng không phải một người: nó có thể là router, và một người có thể dùng nhiều địa chỉ.

### 2.3 Tập trung sở hữu (8)

Nguồn: số dư tại cutoff, dựng lại từ log `Transfer` trên Ethereum và Base, từ lịch sử giao dịch Helius và Solana Tracker trên Solana. As-of: chỉ lệnh chuyển hoặc giao dịch ≤ `c`.

Khi xếp hạng, đồ án bỏ địa chỉ pool, hook và địa chỉ đốt (burn). Mẫu số là tổng cung tại cutoff. Danh sách ví sàn tập trung chưa có, nên các ví đó (nếu có) vẫn được tính như holder thường.

| Tên | Công thức | Vì sao đưa vào |
|---|---|---|
| `hc_top10_share` | Phần tổng cung của 10 holder lớn nhất | Paper gốc xem > 30% là dấu hiệu rủi ro |
| `hc_top1_share` | Phần tổng cung của holder lớn nhất | Quyền chi phối của một địa chỉ |
| `hc_hhi` | Tổng bình phương tỷ trọng của mọi holder | Tập trung trên toàn bộ phân bố |
| `hc_gini` | Hệ số Gini của số dư | Bất bình đẳng phân bổ |
| `hc_n_holders` | Số địa chỉ có số dư > 0 | Độ rộng sở hữu |
| `hc_pool_share` | Phần tổng cung nằm trong pool và hook | Lượng token sẵn có để mua |
| `hc_holder_growth_3d` | Số holder(c) / số holder(c − 3 ngày) − 1. **Chỉ Ethereum và Base** | Tốc độ mở rộng sở hữu |
| `hc_fresh_top10_share` | Phần tổng cung ở các ví mới trong 10 holder lớn nhất. **Chỉ Ethereum và Base** | Phân tán giả sang ví mới; paper gốc dùng ngưỡng 30% |

**Ví mới (fresh address).** Paper gốc chỉ mô tả ví "không có lịch sử trên chuỗi", không cho số ngày. Đồ án coi một ví là mới khi hoạt động đầu tiên của ví không sớm hơn 7 ngày trước lần đầu ví nhận token. Danh sách 10 holder ở đây còn bỏ creator, factory và địa chỉ đã là contract tại cutoff. Nếu có ví trong 10 chưa xác định được thời điểm đầu, feature để trống.

**Chất lượng ảnh chụp số dư.** Chỉ dùng ảnh chụp được xếp loại `exact` (khớp hoàn toàn các phép đối chiếu đo được) hoặc `approx` (sai lệch trong dung sai). Loại khác thì cả nhóm để trống.

### 2.4 Thanh khoản (4)

Nguồn: dự trữ phía quote ở điểm cuối cùng ≤ `c`, lấy từ dữ liệu on-chain đã thu.

| Loại pool | Cách lấy dự trữ quote |
|---|---|
| Uniswap V2 | Dự trữ thật trong log `Sync` |
| Uniswap V3/V4 | Dự trữ ảo trong khoảng giá hiện tại, từ `sqrtPriceX96` và `liquidity` của log `Swap` |
| PumpSwap (Solana) | Số dư kho quote cộng phần dự trữ ảo ước lượng từ số dư trước và sau swap |

| Tên | Công thức | Vì sao đưa vào |
|---|---|---|
| `lq_liquidity_usd` | 2 × dự trữ quote × giá USD của quote | Độ sâu của pool |
| `lq_price_impact_buy` | (1 + 100 / giá trị USD của phía quote)² − 1, bỏ qua phí | Mức tăng giá tức thời khi mua 100 USD; cốt lõi của LPI |
| `lq_turnover_7d` | Volume USD trong `W7` / `lq_liquidity_usd` | Volume gấp nhiều lần thanh khoản gợi ý vòng quay cao |
| `lq_reserve_quote_change` | Dự trữ quote(c) / dự trữ quote(c − 3 ngày) − 1 | Thanh khoản được thêm hay rút |

Giá USD của quote là trung vị theo giờ của tỷ số giữa giá đóng cửa nến giờ (USD) và giá khớp theo quote trong cùng giờ. Với pool V3/V4, price impact chỉ đúng khi lệnh 100 USD không vượt khỏi khoảng giá hiện tại.

### 2.5 Hành vi người tạo token (8)

Nguồn: giao dịch tạo contract, log `Transfer`, lịch sử giao dịch của creator trên Ethereum và Base; giao dịch tạo token pump.fun trên Solana. As-of: chỉ giao dịch ≤ `c`.

| Tên | Công thức | Vì sao đưa vào |
|---|---|---|
| `cr_deploy_to_pool_hours` | Ethereum và Base: giờ từ lúc tạo contract tới lệnh chuyển đầu tiên vào pool. Solana: giờ từ lúc tạo token tới lúc chuyển sang PumpSwap | Thời gian chuẩn bị. **Hai định nghĩa khác nhau giữa các chuỗi** |
| `cr_via_factory` | 1 nếu token tạo qua factory hoặc launchpad | Phân bổ ban đầu khác token tự triển khai |
| `cr_creator_share` | Phần tổng cung creator nắm tại `c`. **Chỉ Ethereum và Base** | Quyền chi phối của creator |
| `cr_creator_outflow_share` | Lượng token creator đã chuyển đi / tổng cung; cộng dồn nên có thể > 1. **Chỉ Ethereum và Base** | Creator phân phối hoặc bán |
| `cr_creator_sold_to_pool_share` | Phần chuyển thẳng vào pool / tổng cung. **Chỉ Ethereum và Base** | Creator bán trực tiếp |
| `cr_creator_trade_share_7d` | Tỷ trọng volume `W7` của ví creator | Creator tự giao dịch |
| `cr_creator_sell_share_7d` | Tỷ trọng volume `W7` do creator bán | Creator bán trước cutoff |
| `cr_serial_deployer` | 1 nếu creator đã tạo ít nhất 1 token khác đến `c`. **Chỉ Ethereum và Base** | Người tạo nhiều token |

Tỷ trọng giao dịch của creator là cận dưới: creator dùng ví khác thì dữ liệu không thấy. Creator là contract hoặc ví có lịch sử quá dày thì số token đã tạo để trống, không coi là người tạo hàng loạt.

## 3. Độ phủ

Bảng đếm số token mới (nhóm A và B) có ít nhất một giá trị trong nhóm. Tập phát triển gồm train và validation.

| Nhóm | Base (26) | Ethereum (41) | Solana (104) | Phát triển (171) | Test (93) |
|---|---:|---:|---:|---:|---:|
| Giá và khối lượng | 26 | 41 | 104 | 171 | 93 |
| Hoạt động giao dịch | 26 | 40 | 100 | 166 | 90 |
| Tập trung sở hữu | 24 | 33 | 83 | 140 | 86 |
| Thanh khoản | 26 | 41 | 100 | 167 | 90 |
| Hành vi creator | 26 | 41 | 104 | 171 | 93 |

Độ phủ không đều bên trong một nhóm:

| Feature | Base (26) | Ethereum (41) | Solana (104) | Test (93) |
|---|---:|---:|---:|---:|
| `vp_volatility_1h_7d` | 22 | 39 | 97 | 80 |
| `hc_holder_growth_3d`, `hc_fresh_top10_share` | 24 | 33 | 0 | 41 |
| `cr_creator_share`, `cr_creator_outflow_share`, `cr_creator_sold_to_pool_share` | 24 | 33 | 0 | 41 |
| `cr_serial_deployer` | 16 | 41 | 0 | 40 |
| `cr_deploy_to_pool_hours` | 24 | 36 | 104 | 92 |

Sáu cột ghi 0 ở Solana khuyết ở **mọi** token Solana, cả trong tập test. Trong năm token phát triển thiếu nhóm giao dịch, một token Ethereum có khoảng một nửa log `Swap` không giải mã được, còn bốn token Solana dừng thu trước đầu cửa sổ.

Nhóm C (token tham chiếu lâu đời) chỉ có hai nhóm giá và giao dịch, nên không được chấm bằng mô hình chính.

## 4. Xử lý giá trị thiếu

1. Bảng feature để trống giá trị không đo được, không điền 0. Số 0 là một giá trị thật, ví dụ creator không nắm token nào.
2. Khi học mô hình, giá trị thiếu được điền bằng **trung vị của tập học**. Với sáu cột khuyết ở Solana, trung vị này chỉ đến từ Ethereum và Base.
3. Mô hình có thêm một cờ khi token thiếu **toàn bộ** một nhóm. Trên tập phát triển, cờ này tồn tại cho ba nhóm: giao dịch, tập trung sở hữu, thanh khoản. Cờ không cho biết các trường hợp thiếu một phần như sáu cột ở Solana.
4. Trong hai bảng điểm theo luật, feature thiếu thì cờ tương ứng không bật. Token thiếu dữ liệu vì vậy có thể nhận điểm thấp mà không phải vì ít rủi ro.

Dữ liệu thiếu không ngẫu nhiên: pool giao dịch dày dễ chạm trần thu thập hơn. Mô hình có thể học một phần từ mẫu thiếu và từ khác biệt giữa các chuỗi. Các bước biến đổi còn lại xem [MODEL.md](MODEL.md).

## 5. Cột phụ không đưa vào mô hình

Mã nguồn còn tính một số cột dùng để kiểm tra hoặc mô tả, ví dụ `vp_ret_1d`, `tg_n_swaps_7d`, `hc_nakamoto`, `hc_burn_share`, `cr_creator_received_share` và các số liệu LP token chỉ có ở pool V2. Chúng không nằm trong 42 ứng viên. Đồ án cũng không phân tích mã contract (quyền mint, blacklist, thuế giao dịch) và không theo dõi kết cục các token trước đó của creator.
