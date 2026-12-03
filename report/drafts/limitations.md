# Draft — Limitations (non-results)

> Drafted 2026-12-03 [claude, second session]; mandatory section per `docs/WRITING_GUIDE.md` §5. This draft lists **design and data-coverage limitations known before the model results**. Dataset facts (sample sizes, coverage counts) are measured; they are marked ⟳ and must be re-read from the files at writing time (14–25/12), because collection may still change them. Limitations that depend on model results (e.g., how much missing holder data hurts accuracy) are left as `TODO` slots.
> Paragraph roles are in HTML comments; remove them in the final version.

## Mini-outline

1. Sample coverage: which tokens can enter the sample at all (launch venues, chains, windows, activity filter).
2. Sample size and composition: small n, deliberate A:B ratio, Base without group A.
3. Observation limits: one pool per token, a 7-day swap window, swap caps, addresses ≠ people.
4. Missing data that is not random: holders, liquidity models, group C on Base.
5. Measurement validity: heuristic thresholds, unverified paper details, label definition, outcome ≠ intent.

## Draft text

### Limitations

<!-- role: coverage — who can enter the sample -->
**Which tokens can enter the sample.** Candidate lists come from pool-creation logs of selected factories (Ethereum, Base) and from pump.fun migration transactions (Solana), so pools that later died are included. Coverage is still partial in three ways. On Solana, only tokens that graduated from pump.fun are covered; tokens launched elsewhere (e.g., other launchpads or direct pool creation) are missing. On Base, we scanned 20 randomly chosen days instead of the full window, and Slipstream pools are not supported. Free OHLCV data reaches only 180 days back, which bounds the study window. Screening stopped at a pre-set number of randomly ordered pools per chain (Ethereum 10,000, Base 30,000, Solana 5,000) ⟳, so each sample is a random subset of the candidates, not the full population.
<!-- role: coverage — activity filter -->
Two sampling rules further restrict the population. A token's cutoff is set at its seventh full trading day, and only tokens still active at the cutoff are kept (mean daily volume over the previous 7 calendar days ≥ 1,000 USD). We adopted the activity rule because, without it, most Solana candidates had already collapsed before the cutoff, and the label would only describe tokens that were already dead (`docs/PLAN.md` §4.1). As a consequence, our prediction results apply only to tokens that survived their first week, not to all newly launched tokens.

<!-- role: size and composition -->
**Sample size and composition.** The final sample is smaller than planned: 139 tokens in groups A and B and 47 reference tokens in group C, against a plan of 300 ⟳. Only 92 A + B tokens have labels before the test period, with 25 positives ⟳, so confidence intervals are wide and per-chain conclusions are weak. Group A (tokens that at least doubled before the cutoff) is over-represented relative to the market by design. Precision and PR-AUC computed on A + B therefore depend on the A:B ratio we chose and are not population estimates; the naive "price > +100%" baseline coincides with group A membership. Base has no group-A token after screening 30,000 pools ⟳, so A-versus-B comparisons exclude Base.

<!-- role: observation limits -->
**What we can observe for each token.** We follow one pool per token (the most liquid at the cutoff), so wash trading in other pools is missed. Swap-level verification covers only the 7 days before the cutoff, so a screening flag on an earlier day cannot be verified. Each token is capped at 50,000 swaps read backwards from the cutoff; tokens above the cap are marked partial, and their swap-based features are left empty. These are the most active tokens. A "trader" is an address: on EVM chains it is the transaction sender, which may be a router, bot, or relayer; on Solana, we attribute a swap to the balance owner that signed, or to the fee payer when the owner is a program-derived account. One person may control many addresses, so maker-level criteria can both over- and under-state coordination. Amounts are measured in the pool's quote asset rather than USD, which is exact for ratios within a pool but ignores intraday quote-price moves.

<!-- role: non-random missingness -->
**Missing data that is not random.** Holder snapshots are rebuilt from transfer history and kept only if they match on-chain balances within 0.01% of supply. Tokens that fail are left empty. On Solana, tokens with more than 60,000 historical transactions were not rebuilt, and tokens using the classic SPL program cannot be rebuilt reliably, so holder features are missing mostly for the most active tokens ⟳. Liquidity for Uniswap V3/V4 pools uses virtual reserves, which are exact only while a 100 USD trade stays within the current price range. For PumpSwap, the virtual quote reserve is estimated from vault balances because the documented field was observed to be non-zero in some pools. Group C on Base has no swap data, because the provider's Base service was unavailable during collection ⟳.
<!-- TODO (after model results): report how results change when only tokens with complete feature groups are used, and whether missingness indicators carry signal. -->

<!-- role: measurement validity -->
**Measurement validity.** The indicator thresholds are heuristics taken from [Mongardini26]. Where the PDF leaves a detail unspecified (zero-risk formula, minimum days for a coordinated network, rug-pull window and reference volume, RSI period, dump window), we follow the authors' released code and report sensitivity to neighbouring values. Our replication therefore matches the paper's code where the code is explicit, not necessarily its intent. Our group A (≥ 2× before the cutoff, only pre-cutoff data) differs from the paper's high-return set (> 100% over a three-month window), so prevalence comparisons with the paper (RQ1) are indicative, not like-for-like. The outcome label is defined on the daily close. A token that stops trading soon after its cutoff without a recorded ≥ 80% drop is labelled negative even if it is effectively dead (`docs/GATE_0612_REVIEW.md` F1). Finally, an outcome label or an indicator match describes price and trading patterns; neither establishes intent, and market-wide declines can produce the same outcome.
<!-- TODO: if the team adopts a "silent tail" label variant as sensitivity, replace the sentence on F1 with its result. -->

## Self-review checklist

| Check | Status |
|---|---|
| Each limitation states its consequence for the conclusions | pass |
| No model result claimed | pass (TODO slots only) |
| Dataset counts traceable and flagged for re-check | pass (⟳) |
| Swap cap is 50,000 (WRITING_GUIDE §5 still says 10,000; PLAN §4.3 was updated 20/11) | pass: draft uses 50,000. **Update WRITING_GUIDE §5** (owned by the other session) |
| Wording neutral ("signals", "patterns") | pass |

## Claim–evidence map

| Claim | Evidence | Status |
|---|---|---|
| Candidate sources; Solana = pump.fun graduates only; Base 20 random days; no Slipstream | `docs/PLAN.md` §4.2, §7 (risk table) | supported |
| Screening caps 10,000 / 30,000 / 5,000, all reached | `data/interim/task2/screening/*/progress.json` (`stop_reason: budget_exhausted`) | supported ⟳ |
| Cutoff at 7th full trading day; activity filter ≥ 1,000 USD; reason | `docs/PLAN.md` §4.1 (sửa 13/11), §5.3; `docs/WRITING_GUIDE.md` §5 | supported |
| 139 A + B, 47 C; 92 labelled, 25 positives | `screening/*/selected.csv`, `screening/group_c/selected_c.csv`; `data/interim/task2/gate_2911/final_2026-11-30/` | supported ⟳ |
| Base has no group A | `screening/base/selected.csv` | supported ⟳ |
| One pool/token; 7-day swap window; 50,000 cap read backwards | `docs/PLAN.md` §4.1, §4.3 (sửa 20/11); `configs/chains.yaml` `swap_cap_per_token` | supported |
| Solana trader attribution rules | `docs/LOG.md` 2026-12-02 (rules 6–7 of `solana_swaps.py`) | supported |
| Holder tolerance 0.01%; Solana 60,000 history cap; SPL classic | `configs/chains.yaml` `holder_snapshot`; `data/interim/solana_holders/manifest.csv` | supported ⟳ |
| Virtual-reserve approximation; PumpSwap virtual quote | `docs/FEATURES.md` §3.4; `docs/PLAN.md` §7 (sửa 01/12) | supported |
| Base group C without swaps (provider outage) | `docs/LOG.md` 2026-12-02 | supported ⟳ |
| Silent-tail tokens labelled negative | `docs/GATE_0612_REVIEW.md` F1 | supported (definition issue; decision pending) |
