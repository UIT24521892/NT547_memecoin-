# Draft — Background (non-results)

> Drafted 2026-12-03 [claude, second session] with skill `research-paper-writing` and the overrides in `docs/WRITING_GUIDE.md` (no SOTA framing; thresholds cited with page; "unverified" kept verbatim). **No result of this project appears here.** Indicator thresholds match `configs/thresholds.yaml` (version 1) and `docs/THRESHOLD_AUDIT.md`.
> Paragraph roles are marked with HTML comments; remove them in the final version. `TODO` items must be resolved before submission.

## Mini-outline

1. AMM pools and why price moves with trade size (x·y = k, the paper's +300% example).
2. Concentrated liquidity (V3/V4) and PumpSwap: why the V2 formula still applies locally, through virtual reserves.
3. The two manipulation indicators we re-implement: wash trading (screen → maker-day verification) and LPI (screen → buy ratio and trader count).
4. Outcome rules: rug pull and pump-and-dump, used as outcome descriptions, not as proof of intent.
5. As-of features and temporal evaluation: why a random split overstates performance here.

## Draft text

### III. Background

<!-- role: opening — AMM mechanics -->
**Constant-product AMMs.** Most meme coins trade in a decentralized-exchange pool that holds two reserves: x units of a quote asset (e.g., WETH, SOL) and y units of the token. A Uniswap V2-style pool keeps the product k = x·y constant during a swap, ignoring fees [UniswapV2]. The spot price of the token is p = x/y. Buying the token adds quote Δx to the pool and removes tokens, so the new price is p' = (x + Δx)² / k, and the relative price change is
(p'/p) − 1 = (1 + Δx/x)² − 1.  (1)
<!-- role: evidence — worked example from the paper -->
Eq. (1) explains why thin pools are easy to move. In the example of [Mongardini26] (§5.3, p. 3941), a pool holds 0.01 ETH and 100 MEME, so k = 1 and p = 0.0001 ETH. Buying 50 MEME requires the pool to keep 1/50 = 0.02 ETH, so the buyer adds 0.01 ETH. The new price is 0.02/50 = 0.0004 ETH, a +300% change from a single 0.01 ETH trade. The buyer's average execution price is 0.01/50 = 0.0002 ETH, which is lower than the final spot price. We use Eq. (1) with Δx equal to 100 USD as a "price impact of a 100 USD buy" feature.

<!-- role: opening — beyond V2 -->
**Concentrated liquidity and virtual reserves.** In Uniswap V3 and V4, liquidity providers place liquidity within price ranges, so the pool does not follow x·y = k over the whole price curve [UniswapV3]. Within the current price range, however, the pool behaves like a constant-product pool with *virtual reserves*. The contract stores the active liquidity L and the square-root price √P, from which the virtual reserves are x = L/√P and y = L·√P ([UniswapV3] §6.2.1).
<!-- TODO: verify the two formulas against the PDF image of [UniswapV3] §6.2.1; the Markdown conversion dropped the equations (docs/READING_GUIDE.md §9). -->
<!-- role: design consequence -->
Eq. (1) therefore remains a valid approximation for V3/V4 pools as long as the trade stays inside the current price range. We read L and √P from each pool's `Swap` event, which records the state after the swap. On Solana, most sampled tokens graduate from the pump.fun bonding curve to PumpSwap, which its documentation describes as a constant-product AMM. Its effective quote reserve is the quote-vault balance plus a field named `virtual_quote_reserves` [PumpSwapDocs].
<!-- TODO: add [PumpSwapDocs] reference (pump-public-docs, PUMP_SWAP_README.md, read 2026-12-01; docs/LOG.md 2026-12-01 khuya). -->

<!-- role: opening — wash trading definition -->
**Wash trading.** Wash trading creates trading volume without a real change of ownership: the same party, or a coordinated group, both buys and sells. [Mongardini26] detects it in two phases (§5.2.1–5.2.2, p. 3939). The *screening* phase flags a day when daily volume rises by more than 500% relative to the previous day while the absolute price change stays below 5%. The *verification* phase examines the makers (trading addresses) on flagged days and applies three criteria:
(i) a **zero-risk position**: a maker buys and sells nearly the same amount on the same day, allowing a 2% difference. We follow the authors' notebook, |B − S| / (B + S) ≤ 2%, because the PDF does not give the formula.
(ii) **circular volume**: at least 99% of the day's volume comes from makers who both bought and sold that day.
(iii) a **coordinated network**: makers who appear on every flagged day of a token. The minimum number of days is not given in the PDF; the authors' code requires more than one day.
<!-- role: limitation of the definition -->
These criteria describe the *shape* of trading at the address-day level. They do not prove common ownership, and legitimate arbitrage bots or market makers can produce the same balanced pattern. We therefore report verified days as signals "consistent with" wash trading.

<!-- role: opening — LPI definition -->
**Liquidity Pool-Based Price Inflation (LPI).** LPI, defined by [Mongardini26] (§5.3.1, p. 3941), uses Eq. (1) on purpose: a small amount of capital, spent in a thin pool, produces a large price increase. In the screening phase, a day is flagged when the daily close rises by more than 100% while volume increases by at most 20% relative to the previous day, or while daily volume stays below 1,000 USD. In the verification phase, a flagged day is confirmed when buys make up at least 90% of the day's volume and at most 10 distinct trading addresses are active. A price surge alone is not evidence of LPI; confirmation needs the buy-side concentration observed in swaps.

<!-- role: opening — outcome rules -->
**Outcome rules: rug pull and pump-and-dump.** [Mongardini26] identifies two profit-extraction patterns from price and volume (§6, p. 3942). A *rug pull* day is one on which the daily close falls by more than 99% and volume then stays below 1% in the following days. In the PDF, the number of following days and the reference volume are unverified; the authors' code uses the two days after the crash and the volume of the crash day. A *pump-and-dump* is found on hourly candles: the Relative Strength Index (RSI) exceeds 80 at the peak; the price rises by more than 50% from a local low within 24 hours, with volume up by more than 500%; the price then falls by more than 30%; and average volume after the dump drops below 50% of the pump-phase volume. The RSI period and the dump window are not stated in the PDF; we follow the authors' code (6-hour RSI, 48-hour dump search).
<!-- role: framing -->
We use these rules to *describe outcomes*. A rule match means the price and volume took this shape; it does not establish who caused it or why.

<!-- role: opening — evaluation concept -->
**As-of features and temporal evaluation.** Our prediction setting assigns each token one decision time, the *cutoff*. A feature may use only data timestamped at or before the end of the cutoff day. The label uses only data in the following H = 30 days. If tokens were split randomly into training and test sets, a model could learn market conditions from tokens whose cutoff falls *after* those of the test tokens, and would appear better than it would be in real use (look-ahead bias, a form of data leakage). We therefore assign training, validation, and test sets by cutoff date, separate consecutive sets by a gap of at least H days so label windows do not overlap, and run the test set only once.

## Self-review checklist

| Check | Status |
|---|---|
| Each paragraph has one message stated first | pass |
| Every threshold cites the paper section/page or the authors' code | pass |
| "Unverified in the PDF" wording kept where `THRESHOLD_AUDIT.md` requires it | pass (zero-risk formula, coordinated days, rug window, RSI/dump windows) |
| No result of this project | pass: no counts, no self-check numbers (they belong to Method/Evaluation) |
| Price surge never presented as a label | pass |
| Eq. (1) consistent with code | pass: `src/memecoin/features/liquidity.py:57-63`, test `tests/test_amm.py:7` |

## Claim–evidence map

| Claim | Evidence | Status |
|---|---|---|
| Example: 0.01 ETH / 100 MEME, buy 50 → +300%, cost 0.01 ETH | [Mongardini26] §5.3 p. 3941; `docs/THRESHOLD_AUDIT.md` §3; `tests/test_amm.py:7` | supported |
| Price change = (1 + Δx/x)² − 1 for a fee-less V2 pool | Derivation from x·y = k; equals `price_change_for_quote_in(fee=0)` (`tests/test_features_liquidity.py`) | supported |
| V3 virtual reserves x = L/√P, y = L·√P | [UniswapV3] §6.2.1 | needs evidence (check PDF image) |
| PumpSwap is constant-product with `virtual_quote_reserves` | pump-public-docs `PUMP_SWAP_README.md`, read 2026-12-01 (`docs/LOG.md`) | supported (add reference entry) |
| Wash screening > 500% volume and < 5% price | [Mongardini26] §5.2.1 p. 3939 | supported |
| Zero-risk formula from the notebook; coordinated > 1 day from code | `docs/THRESHOLD_AUDIT.md` §2; `configs/thresholds.yaml` `wash_trading` | supported |
| LPI thresholds (> 100%, ≤ 20% or < 1,000 USD; ≥ 90% buys, ≤ 10 traders) | [Mongardini26] §5.3.1 p. 3941 | supported |
| Rug and P&D rules; details from code where PDF is silent | [Mongardini26] §6.1–6.2 p. 3942; `configs/thresholds.yaml` `rug_pull`, `pump_and_dump` | supported |
| H = 30 and the split rules | `docs/PLAN.md` §5 | supported (design) |
