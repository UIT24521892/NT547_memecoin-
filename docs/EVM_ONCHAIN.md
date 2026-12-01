# Thu dữ liệu on-chain EVM: Transfer, Mint/Burn/Sync, LP token, creator (cập nhật 2026-12-01)

> Đoạn để dán vào `docs/COLLECTOR_RUNBOOK.md`. Số "ước tính" là ngoại suy từ token thử, không phải số đo toàn tập. Chưa có kết quả toàn mẫu khi viết.

## 1. Module làm gì và vì sao

Ba nhóm feature (holder, thanh khoản, creator) cần dữ liệu on-chain của Ethereum/Base. Với mỗi token, module thu từ lúc token ra đời **đến hết ngày cutoff** (không bao giờ quá: sau cutoff là rò rỉ tương lai):

| Dữ liệu | File (`data/interim/evm_onchain/<chain>/`) | Bảng schema |
|---|---|---|
| Log `Transfer` ERC-20 của token | `tokens/<token>/transfers.csv` | `transfers` |
| `Mint`/`Burn`/`Sync` của pool V2 (Uniswap V2, Aerodrome classic) | `tokens/<token>/liquidity_events.csv` | `liquidity_events` |
| `Transfer` của LP token (pair V2 chính là LP token) | `tokens/<token>/lp_transfers.csv` | (mới) |
| Creator, factory, tx và thời điểm tạo contract | `creator_history.csv` | `creator_history`, `tokens.creator` |
| Số dư mọi ví tại cutoff, dựng từ Transfer | `holder_snapshots.csv` | `holder_snapshots` |
| Số dư LP và tóm tắt LP (creator/burn/contract/top) | `lp_holder_snapshots.csv`, `lp_summary.csv` | (mới) |
| Tiến độ, cờ partial, kiểm tra chéo, số lần gọi | `tokens/<token>/manifest.json`, `manifest.csv` | |

Mã: `src/memecoin/collect/evm_onchain.py` (thu, giải mã, kiểm tra), `src/memecoin/features/holder_snapshot.py` (hàm thuần dựng số dư và tỷ trọng LP), `scripts/collect_evm_onchain.py` (chạy). Raw HTTP nằm ở `data/raw/<ngày>/…` (chỉ ghi thêm). Các bảng gộp được ghi lại sau mỗi token và chạy tập con (`--pool`, `--limit-tokens`) chỉ thay hàng của token đó.

### Holder snapshot (ảnh chụp người nắm giữ)
- **Như trẻ 5 tuổi:** chụp một tấm ảnh xem ai đang cầm bao nhiêu đồng xu của token vào đúng ngày cutoff.
- **Học thuật:** b(a, t) = Σ Transfer vào a − Σ Transfer ra khỏi a với mọi Transfer có thời gian ≤ t; ví zero là nguồn mint/đích burn. Từ đó tính top-k share, HHI, Gini, Nakamoto. Chỉ đúng khi có đủ lịch sử từ lúc mint: nếu `transfers_partial`, có log bị bỏ qua hoặc có số dư âm, hàm **từ chối** (`SnapshotNotReconstructable`) thay vì trả tỷ trọng sai.
- **Đời thường:** sổ cái của lớp: muốn biết bạn nào giữ bao nhiêu kẹo hôm thi giữa kỳ thì phải cộng mọi lần cho/nhận từ ngày đầu năm; thiếu trang đầu thì con số sai.

### Liquidity event (sự kiện thanh khoản)
- **Như trẻ 5 tuổi:** cái hộp chung đựng tiền và token để mọi người đổi qua lại; mỗi lần ai bỏ thêm, lấy bớt hay đổi, hộp ghi "giờ trong hộp còn bao nhiêu".
- **Học thuật:** pool V2 phát `Mint` (thêm thanh khoản), `Burn` (rút), `Sync` (chốt dự trữ reserve0, reserve1 sau mỗi thay đổi). Reserve cuối trước cutoff cho giá và độ sâu; chuỗi Burn gần cutoff là dấu hiệu rút thanh khoản.
- **Đời thường:** quầy đổi tiền ở chợ: sổ ghi mỗi lần chủ quầy thêm vốn, rút vốn và số dư két sau mỗi giao dịch.

### LP lock / LP burn (khoá hoặc đốt LP)
- **Như trẻ 5 tuổi:** khi bạn bỏ tiền vào hộp chung, bạn nhận một tấm vé "tôi có phần trong hộp". Nếu bạn vứt vé đi (đốt) hoặc cất vào két có khoá thời gian (khoá), bạn không thể lấy tiền ra nữa.
- **Học thuật:** người cấp thanh khoản nhận LP token đại diện phần sở hữu pool; nắm LP là nắm quyền rút thanh khoản (Burn). "LP burn" = gửi LP tới địa chỉ burn (zero/0x…dEaD) nên không ai rút được; "LP lock" = gửi LP cho contract khoá theo thời hạn. Nếu creator giữ phần lớn LP chưa khoá thì có thể rút thanh khoản bất cứ lúc nào (một dấu hiệu rủi ro, không phải bằng chứng thao túng). Đo: tỷ trọng LP của creator, đã burn, nằm ở contract, của holder lớn nhất.
- **Đời thường:** chủ quầy đổi tiền ở chợ vứt chìa khoá két xuống sông (burn) hoặc gửi chìa cho ban quản lý chợ giữ đến hết tháng (lock): khách yên tâm hơn vì chủ quầy không thể vét két.
- Quy ước ở module: `contract_share_checked` chỉ gồm holder trong top-N đã kiểm `is_contract`; module **không gọi tên locker**; contract chưa chắc là locker (có thể là router, vault…). Phần chưa kiểm ở `contract_unchecked_share`. Pair V2 luôn khoá 1.000 wei LP ở ví zero; nó nằm trong `burn_share` (rất nhỏ). `lp_burned_over_minted` = LP đã bị đốt khi rút thanh khoản / tổng LP đã mint (khác với "LP burn" kiểu gửi tới dead). Pool V3/V4: vị thế là NFT hoặc sổ cái singleton nên `lp_status: unsupported`, không có giá trị.

## 2. Quy ước

- **As-of:** dải đọc kết thúc ở giây cuối của ngày cutoff (cùng quy ước với swap, gồm cả ngày cutoff). Log có `timeStamp` sau mốc đó bị loại và đếm ở `after_cutoff_dropped` (bình thường). Log `removed`, sai địa chỉ/topic hoặc **ngoài dải block vừa hỏi** làm collector **ném lỗi** (không bỏ lặng lẽ).
- **Cap và partial:** đọc từ cutoff lùi về (mới nhất trước); chạm trần thì `transfers_partial=true`, giữ phần mới nhất, **không** dựng snapshot. Cap là tham số bắt buộc (`--transfer-cap`, `--sync-cap`, `--lp-cap`). Cờ partial nằm cả trong CSV (`transfers_partial` ở transfers/lp_transfers, `partial` ở liquidity_events). Một block có ≥ 1.000 log của cùng địa chỉ/topic cũng là partial (`block_hits_row_cap`). `--max-calls` chỉ đếm lần gọi **mạng**, nên chạy lại tiến xa hơn nhờ cache.
- **Transfer chuẩn:** đúng 3 topic (from, to indexed) và `data` đúng một word 32 byte; log khác (ERC-721, from/to không indexed, data lạ) được đếm ở `skipped_non_erc20` và **làm snapshot bị từ chối**.
- **Kiểm tra chéo (độc lập với chính log Transfer đã đọc):**
  1. `sync_all`: với **mọi** Sync của pool V2, reserve phía meme = số dư meme của pool dựng từ Transfer ngay trước log Sync đó.
  2. `eth_call`: `totalSupply()` và `balanceOf(top-3 holder)` tại block cuối ngày cutoff so với số dư dựng lại (LP: `totalSupply()` và holder lớn nhất). Dùng cho **mọi** token, kể cả V3/V4.
  - Nhận xét: "tổng số dư = mint − burn" chỉ là assertion nội bộ (luôn đúng theo cách tính), **không** được báo là kiểm tra đã đạt.
  - `sanity_status` = `fail` nếu bất kỳ kiểm tra nào lệch; `pass` nếu có ít nhất một kiểm tra đạt và không lệch; `unchecked` nếu không kiểm tra nào chạy được (khi đó `status=ok_unchecked`). `status=ok` chỉ khi `pass`. `holder_snapshots.complete` = false khi `sanity_status=fail`; cột `sanity_status` có trong từng hàng.
- **Đo eth_call (2026-11-30):** Blockscout module `proxy` với block tag trả HTTP 400 `{"message":"Unknown module"}` ở Base (`api.blockscout.com/8453/api`) và HTTP 400 ở Ethereum (như ghi chú cũ). dRPC `eth_call` với block lịch sử chạy được ở **cả hai chuỗi**: Base qua `fallback_logs` đã cấu hình; Ethereum dùng cùng key với đường dẫn `https://lb.drpc.live/ethereum` (script tự đổi đường dẫn, không sửa `configs/`). Mỗi token tốn ~4–6 lần gọi dRPC (1,9 lần/giây).
- **Aerodrome classic:** đối chiếu `IPool.sol` của Aerodrome (2026-11-30): `Mint(address indexed sender,uint256,uint256)`, `Burn(address indexed sender,address indexed to,uint256,uint256)`, `Sync(uint256,uint256)`. Khác chữ ký Uniswap V2 nên có bảng topic riêng. Chưa chạy thật trên pool Aerodrome nào (mẫu train không có), mới có unit test.
- **Pool V3/V4:** `liquidity_status: unsupported` và `lp_status: unsupported`; không có reserve, không có LP.
- **Cờ holder** (chỉ ghi, mẫu số là quyết định ở giai đoạn feature): `is_pool` (MỌI pool ứng viên của token trong `pool_candidates.csv`; với V4 là PoolManager), `is_selected_pool`, `is_hook` (địa chỉ hook V4 khác 0), `is_burn` (ví zero, `0x…dEaD`, `0x…0001`, `0xdead…42069`; trong pilot chỉ gặp ví zero; địa chỉ vanity kết thúc "dead" như `0x00004d56…dead` **không** phải burn), `is_creator` (`contractCreator`), `is_factory` (`contractFactory`), `is_contract` (True/False cho top-N holder theo số dư, qua `getcontractcreation` 10 địa chỉ/lần; **để trống** với holder ngoài top-N, không đoán), `is_known_cex` (luôn false).
- **Creator và factory:** Blockscout trả `contractCreator` (địa chỉ gửi giao dịch tạo) và `contractFactory` (contract trung gian, nếu có) là hai trường riêng; module giữ cả hai. Ví dụ token `0xe3e3fb2f…` (Ethereum): `contractFactory` = `0x84bf0d14…`, còn `contractCreator` = `0xaced1b5e…` là ví đang giữ ~17% cung. Tức `is_creator` thường gắn đúng ví deploy, còn contract factory được gắn riêng `is_factory`.
- **Quan sát cho kiểm tra thủ công:** token Base `0x3e33f328…` trong ngày cutoff bị launcher đốt token ra khỏi pool và mint khoảng 5,19e33; tỷ trọng theo cung cấp của token này phụ thuộc mẫu số. Pilot lần hai còn cho thấy `eth_call` **lệch** `totalSupply` ở 2 trong 3 token Base (xem Mục 3): các token kiểu này có thay đổi số dư không phát đủ Transfer (thuế/reflection/burn không phát log); phải đọc `supply_rel_diff` rồi mới quyết định có dùng holder feature của chúng.

## 3. Số liệu thử (pilot: 3 token train V2 mỗi chuỗi, nhỏ/vừa/lớn theo số swap)

Đã chạy 2026-11-30 bằng bản đầu; chạy lại bản sau-sửa lỗi từ cache cho **cùng transfers, liquidity_events và số dư** (so từng dòng, 6/6 token giống hệt). Bản sau-sửa thêm LP và `eth_call` nên có kết quả mới:

| Chuỗi | Token | Transfer | Sync (mọi cái) | `eth_call` supply/top-3 | LP |
|---|---|---:|---|---|---|
| Base | 0x80394b07… | 1.223 | đạt 679/679 | đạt | đạt |
| Base | 0x3e33f328… | 4.453 | đạt 4.395/4.395 | **lệch** (supply, 2/3 holder) | đạt |
| Base | 0x66989231… | 6.220 | đạt 6.136/6.136 | **lệch** (supply; top-3 holder khớp) | đạt |
| Ethereum | 0x66666a77… | 387 | đạt | đạt | đạt |
| Ethereum | 0x5c36660f… | 7.233 | đạt | đạt | đạt |
| Ethereum | 0xa2d6e595… | 20.831 | đạt | đạt | đạt |

Hai token Base "lệch" là kết quả của kiểm tra mới (kiểm tra cũ, chỉ so Sync cuối, không phát hiện được): Sync khớp từng cái nhưng tổng cung dựng lại khác `totalSupply()` tại block cutoff. Chi tiết (`supply_rel_diff`, từng holder) ở `manifest.json` của token, mục `sanity.eth_call`.

**Ngoại suy toàn mẫu (ƯỚC TÍNH)**: pilot lần hai chạy từ cache nên không dùng để ước thời gian. Số đo lần đầu (khi key bận): Ethereum ~90 lần gọi/token, ~290 giây/token; Base ~25 lần, ~190 giây/token; thêm LP Transfer (+~25–33% lần gọi cho token V2), top-N contract (1–3 lần/token) và ~5 lần dRPC/token. Số đo thật của lần chạy toàn mẫu: xem `data/interim/evm_onchain/full_run_2026-11-30.log` (dòng nào cũng in thời gian trung bình/token và ETA).

## 3b. Lượt chạy đủ 74 token (2026-12-01) và xếp loại snapshot

Chạy với trần 50.000 Transfer / 20.000 Mint-Burn-Sync mỗi loại / 20.000 Transfer LP, top-20 holder, cả 3 split (sinh viên cho phép 30/11). Dữ liệu: `data/interim/evm_onchain/{base,ethereum}/`.

**Sửa sau lượt chạy đầu (01/12):**
- **Transfer về ví zero không giảm `totalSupply`:** nếu `eth_call` cho thấy `totalSupply` = tổng mint và `balanceOf(0x0)` = tổng Transfer về ví zero thì ví zero là holder thường gắn `is_burn` (`supply_model = zero_address_is_holder`). Hai token Base (`0x9886a904…`, `0x3a512627…`) đạt nhờ sửa này. Transfer về `0x…dEaD` chưa bao giờ làm giảm cung.
- **Block có ≥ 1.000 Transfer:** đọc cả block qua dRPC `eth_getLogs` (cột `saturated_blocks`); không đọc được thì `saturated_block`.
- **Số dư âm:** `balanceOf` tại block tạo contract không bằng phần thiếu ở token nào, nên không thêm "số dư ban đầu"; bằng chứng ở `negative_balance_evidence` trong `manifest.json`.
- **Cột máy đọc được trong `manifest.csv`:** `fail_reason` (`saturated_block`, `transfers_partial`, `skipped_logs`, `negative_balance`, `negative_balance_clamped`, `supply_mismatch`, `holder_balance_mismatch`, `sync_mismatch`, `eth_call_unavailable`), `supply_rel_diff`, `max_balance_rel_diff` (đối xứng, |a−b|/max(a,b)), `n_balance_mismatch`, `balance_mismatch_share_of_supply` (Σ|lệch| của tối đa 150 holder lớn nhất / tổng cung), `negative_share_of_supply`, `quality`, `sync_mismatches`, `supply_model`, `saturated_blocks`.

**Xếp loại `quality` (dung sai `common.holder_snapshot.max_mismatch_share_of_supply` = 1e-4 trong `configs/chains.yaml`; lựa chọn của đồ án, sinh viên chốt 2026-12-01, không lấy từ paper):**
- Ba số đo: lệch `totalSupply` (eth_call), Σ|lệch số dư|/tổng cung của **tối đa 150 holder lớn nhất** (`balanceOf` tại block cutoff, chạy cho MỌI token dựng được, không chỉ token đã lệch), tổng số dư âm/tổng cung. `exact`: cả ba đo được và bằng 0, không kiểm tra nào lệch. `approx`: cả ba đo được và ≤ dung sai (số dư âm được đưa về 0); `complete` vẫn là false. `unchecked`: thiếu số đo (dRPC không trả lời) và không thấy lệch; không bao giờ được coi là `exact`, kể cả khi Sync khớp. `reject`: lệch hơn, có lệch mà thiếu số đo, hoặc không dựng được → feature holder để trống.
- **Bước feature chỉ lọc theo cột `quality` ∈ {`exact`, `approx`}**, không lọc theo `complete` hay `sanity_status`: hàng của token `reject` vẫn nằm trong `holder_snapshots.csv` để điều tra; `lp_summary.csv` phải lọc theo `sanity_status` của chính nó. `approx` chỉ bảo đảm trạng thái số dư TẠI cutoff; token `approx` có Sync lệch trong lịch sử (Base `0xccb655bf…`) thì reserve phải lấy từ chính log Sync.
- Ý nghĩa: với 1e-4, tỷ trọng top-k (k ≤ 150) sai tối đa 0,01 điểm phần trăm. Holder ngoài hạng 150 **không được đối chiếu** ở bất kỳ loại nào, nên số holder và Gini trên phần đuôi là chưa kiểm chứng; với token `approx` chúng có thể sai (Ethereum `0x6167a3e2…`: 129/150 holder đã đối chiếu lệch bụi, còn 33.351 holder chưa đối chiếu; hai token Base có holder log ghi còn token nhưng trên chuỗi bằng 0).

| Chuỗi | Token | `exact` | `approx` | `reject` |
|---|---:|---:|---:|---:|
| Base | 27 | 22 | 3 | 2 |
| Ethereum | 47 | 40 | 2 | 5 |
| Tổng | 74 | 62 | 5 | 7 |

Bảng trên là kết quả SAU khi đối chiếu 150 holder cho mọi token (01/12): cả 62 token `exact` khớp toàn bộ holder đã đối chiếu, không token nào đổi loại so với lượt chỉ kiểm top-3; `quality` trong `holder_snapshots.csv` khớp `manifest.csv` ở cả 74 token. Theo split (exact/approx/reject): Base train 15/2/1, validation 3/0/1, test 4/1/0; Ethereum train 16/2/4, validation 7/0/1, test 17/0/0. Thanh khoản/LP đọc được cho 30 pool kiểu V2 (Base 7, Ethereum 23); 44 pool V3/V4 `unsupported`.

| Token | Loại | Lý do | Lệch lớn nhất / tổng cung |
|---|---|---|---:|
| Base `0x3e33f328…` | approx | 19 holder lệch (phần lớn số dư trên chuỗi = 0, ít nhất 2 ví chỉ lệch rất nhỏ) | 8,8e-12 |
| Base `0xccb655bf…` | approx | pool lệch một hằng số từ block 52.644.766 (241/1.430 Sync) | 4,8e-8 |
| Ethereum `0x6167a3e2…` | approx | contract token âm; 129/150 holder lớn nhất lệch bụi (Σ = 5,2e-9) | 2,2e-7 |
| Base `0x66989231…` | approx | 19 holder có số dư trên chuỗi = 0 | 6,5e-6 |
| Ethereum `0x99991fd6…` (V3) | approx | 2 holder lệch bằng nhau, ngược dấu | 7,7e-6 |
| Ethereum `0x32708538…` (V4) | reject | số dư âm | 1,1e-3 |
| Ethereum `0x4f376ed8…` | reject | 13 địa chỉ âm | 1,3e-3 |
| Ethereum `0xde521cc0…` | reject | 4 holder lệch | 1,8e-2 |
| Ethereum `0x07f2ea62…` | reject | 24 holder lệch | 7,2e-2 |
| Ethereum `0x297a10d1…` | reject | contract token âm | 1,8e-1 |
| Base `0x27740c05…`, `0x1b24ac87…` | reject | > 50.000 Transfer (41 và 47 block ≥ 1.000 Transfer), đọc được ~63% dải block | không đo được |

Các số lệch là mức **tối thiểu** (chỉ đối chiếu tối đa 150 holder lớn nhất; với token âm chưa dựng được thì chỉ là tổng số dư âm). Cơ chế làm số dư đổi không kèm Transfer (thuế, reflection, rebase…) **chưa xác minh** cho token nào. **Độ nhạy dung sai** (số token `exact` + `approx`): 1e-6 → 65; 1e-5 → 67; 1e-4 → 67; 1e-3 → 67; 1e-2 → 69. **Review độc lập (Opus, 01/12)** tìm 4 lỗi, đã sửa cùng ngày: (1) `exact` trước đó chỉ dựa vào `totalSupply` + top-3 holder (trung vị 37% cung Ethereum, 14% cung Base nằm ngoài top-3) → nay luôn đối chiếu 150 holder; (2) Sync khớp mà eth_call không chạy được từng ra `exact` → nay `unchecked`; (3) token lỗi ở lượt chạy sau để lại hàng cũ trong bảng gộp → nay gỡ hàng cũ; (4) `is_contract` tính cả contract tạo SAU cutoff → nay so thời điểm tạo với cutoff. Review cũng xác nhận: không có Transfer sau cutoff, không log trùng, chạy lại offline cho cùng kết quả từng byte. Chưa kiểm: `logIndex` của Blockscout và dRPC có cùng nghĩa trong block bão hoà hay không (chỉ ảnh hưởng phép so Sync).

**Số lần gọi (đo) và credit (ƯỚC TÍNH 20 credit/lần):** lượt đầu Base 1.210 Blockscout + 96 dRPC, Ethereum 2.429 + 189, khoảng 50 phút với 5 tiến trình; dựng lại +53 Blockscout; các lượt sửa Base 1.122 + 113 dRPC, Ethereum 404 + 37; áp dung sai +2 Blockscout + 151 dRPC; đối chiếu 150 holder cho mọi token (sau review) +6.635 dRPC (thử 485, Ethereum 3.839, Base 2.311), 0 Blockscout. Ước ~73.000 credit cho lượt đầu và ~30.500 cho các lượt sửa, chưa kể một lượt thử trần 150.000 trên 2 token Base (ngoài mức đã duyệt, chết giữa chừng vì đầy đĩa, ~580 lần gọi, kết quả không dùng).

## 4. Lệnh

Thử lại: `.venv/bin/python scripts/collect_evm_onchain.py --chain base --pilot --transfer-cap 50000 --sync-cap 20000 --lp-cap 20000 --top-holders 20 --output data/interim/evm_onchain/pilot_rerun/base`

Chạy cả mẫu (Base rồi Ethereum; chạy lại đọc tiếp từ cache; có thể chạy bằng `nohup`):

```
.venv/bin/python scripts/collect_evm_onchain.py --chain base --splits train,validation,test --transfer-cap 50000 --sync-cap 20000 --lp-cap 20000 --top-holders 20
.venv/bin/python scripts/collect_evm_onchain.py --chain ethereum --splits train,validation,test --transfer-cap 50000 --sync-cap 20000 --lp-cap 20000 --top-holders 20
```

## 5. Hạn chế

- `eth_call` phụ thuộc dRPC free (archive state ở block cũ chạy được tại 2026-11-30; có thể đổi). Không có dRPC thì kiểm tra này `unavailable` và token V3/V4 chỉ còn `unchecked`.
- Token có thuế/reflection/burn không phát Transfer cho `sanity_status=fail`: số dư dựng lại không đáng tin tuyệt đối.
- `actor` của Mint là `sender` (thường là router), của Burn là `to`; chưa chắc là người cấp vốn. Cung LP/holder LP dựng từ Transfer của LP token nên đúng hơn cho "ai giữ LP".
- `is_contract` chỉ có ở top-N; contract chưa chắc là locker; chưa có danh sách locker đã xác minh.
- Chưa có "số token creator đã deploy" và `outcome` trong `creator_history`.
- Holder snapshot không loại ví CEX (`is_known_cex` luôn false).
- Token partial hoặc có log bị bỏ qua: không có snapshot.
- Token thiếu snapshot không ngẫu nhiên: 2 token Base bị `reject` vì vượt trần là token bị bot giao dịch dày nhất; 5/7 token `reject` thuộc train Ethereum. Báo cáo phải nêu số token theo nhóm và split.
- V3/V4 không có reserve/LP; Slipstream không hỗ trợ; Aerodrome chưa chạy thật.
- Thời gian thật phụ thuộc tải chung của key Blockscout (Builder đến 2026-12-16).
