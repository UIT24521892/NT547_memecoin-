# Draft — Related Work (non-results)

> Drafted 2026-12-03 [claude, second session] with skill `research-paper-writing` (`references/related-work.md`) and the project overrides in `docs/WRITING_GUIDE.md`. **No result of this project appears here.** Every number below is quoted from a cited paper, with the page where it has been checked against the PDF. Numbers from related papers that are *not yet* checked against their PDF are left out on purpose (`docs/READING_GUIDE.md`).
> Citation keys are placeholders (`[Mongardini26]`); convert them to IEEE numbers when the bibliography is built. `TODO` marks items that must be resolved before submission.
> Paragraph roles are marked with HTML comments and should be removed in the final version.

## Mini-outline

1. Closest work: Mongardini & Mei measure meme-coin manipulation and its sequence. Gap: they measure association over two consecutive windows, not prediction from information available at a cutoff.
2. Wash trading detection: order-book DEX (cycle/position matching) and NFT markets (zero-risk, common funder). Gap: AMM swaps are trader↔pool, so cycle methods do not transfer directly; we use the paper's maker-day criteria.
3. Exit schemes: pump-and-dump (CEX, Telegram-coordinated) and rug pulls (serial deployers, liquidity removal, contract-level risks, ML on V2 pools). Gap: different market structure or labels built from end-of-history information.
4. Positioning: a re-implementation with extensions (fresh 2026 sample, dead pools included, as-of features, temporal split, false-positive group), not a new detection method.

## Draft text

### II. Related Work

<!-- role: opening — scope of the closest line of work -->
**Meme-coin manipulation.** The work closest to ours is the cross-chain measurement study of Mongardini and Mei [Mongardini26]. They curate 34,988 meme coins on Ethereum, BNB Smart Chain, Solana, and Base and define two artificial-growth strategies: wash trading and a new pattern they call Liquidity Pool-Based Price Inflation (LPI). Among 707 tokens whose price rose by more than 100% over a three-month window, they report that 82.89% show at least one of wash trading, LPI, or a strong ownership-concentration anomaly (§5.4, p. 3942). They also report that 62.9% of tokens later involved in pump-and-dump or rug-pull events had previously shown wash trading or LPI (§6.2, p. 3942).
<!-- role: challenge — the gap we target -->
The word "previously" in that result comes from the study design: manipulation is searched in daily data from mid-October 2024 to mid-January 2025, and profit extraction in hourly data from mid-January to mid-March 2025 (§5, §6). The result is therefore a temporal association between two consecutive windows. It does not show how many days of warning a signal gives for an individual token, nor how well signals predict an outcome when only information available before a decision time is used. The study also does not report how often its screening rules flag tokens whose growth is legitimate.
<!-- role: transition -->
Our work re-implements the wash-trading and LPI indicators of [Mongardini26] and asks these two questions directly: per-token prediction under a strict temporal split, and false positives on a reference group of established tokens.

<!-- role: opening — wash trading literature -->
**Wash-trading detection.** Victor and Weintraud [Victor21] detect wash trading on IDEX and EtherDelta, two order-book exchanges on Ethereum. They build a directed multigraph of token flows between traders, take strongly connected components as candidate sets, and then match volumes within time windows to find sets of trades that leave each participant's position nearly unchanged. La Morgia et al. [LaMorgia23] study wash trading of non-fungible tokens (NFTs). They also start from strongly connected components and confirm candidates with several criteria: a zero-risk position after fees, a common funder, a common exit, and self-trades. [Mongardini26] adapts both ideas to meme coins: its zero-risk criterion follows [LaMorgia23], and its circular-volume criterion is inspired by the cycle analysis of [Victor21] (§5.2.2, p. 3939).
<!-- role: challenge -->
These cycle-based methods assume that a trade has a counterparty trader. On an automated market maker (AMM), a swap is between a trader and the pool, so trader-to-trader cycles are not directly observable from swaps. The circular-volume criterion of [Mongardini26] therefore measures maker-day balance, not an actual cycle of token transfers between wallets.
<!-- role: transition -->
We keep the paper's maker-day criteria for comparability and describe them as signals "consistent with" wash trading. Wallet-to-wallet transfer graphs and common-funder analysis are left as future work.
<!-- TODO: Le Pennec, Fiedler & Ante (2021) is cited by [Mongardini26] as a machine-learning approach for ERC-20 wash trading. We have not read it (no local copy; docs/READING_GUIDE.md §11). Read before citing, or drop. -->

<!-- role: opening — exit schemes -->
**Pump-and-dump and rug pulls.** Xu and Livshits [Xu19] study pump-and-dump schemes coordinated on Telegram and executed on centralized exchanges. They model which coin will be targeted using features observed before the announced pump. Their setting differs from ours in two ways: the event is announced in advance, and the market is an order book rather than a newly created AMM pool. Cernera et al. [Cernera23] study Ethereum and BNB Smart Chain tokens traded on Uniswap V2 and its forks. They describe serial token deployers ("token spammers"), very short-lived tokens whose liquidity is removed within a day, and sniper bots that buy right after pool creation. Mazorra et al. [Mazorra22] label rug pulls on Uniswap V2 pools paired with wETH using drops in liquidity or price with no recovery and inactivity, and train classifiers on token-distribution, HHI, graph, and contract features. Zhou et al. [Zhou24] take a contract-level view: their tool analyses EVM bytecode for transfer-logic risks such as blacklists, balance modification, and time limits.
<!-- role: challenge -->
Two issues limit direct reuse for early warning. First, several labels or features are defined with information known only at the end of the observation period, such as a token's lifetime or the fact that liquidity never recovered. Using them as predictors of the same token's future causes look-ahead bias. Second, contract-risk flags from public services reflect the *current* contract state, not the state at an earlier decision time.
<!-- role: transition -->
We therefore reuse ideas but not labels: the serial-deployer count of [Cernera23] and the concentration measures of [Mazorra22] are recomputed as of each token's cutoff. Current-state contract flags (e.g., GoPlus) are excluded from the feature set.
<!-- TODO: Kamps & Kleinberg (2018), the original pump-and-dump definition paper, has not been read yet (docs/READING_GUIDE.md §10). Read the open-access PDF before citing. -->
<!-- TODO: [Mazorra22] — only the arXiv version was read; the journal title differs ("Do Not Rug on Me", Mathematics 2022). Check that the cited version matches the content described here. -->

<!-- role: positioning -->
**Positioning.** Our contribution is a re-implementation with extensions, not a new detection method. Compared with [Mongardini26], we (i) collect a fresh 2026 sample on Base, Ethereum, and Solana from pool-creation logs and migration transactions, so pools that later died are part of the candidate set; (ii) compute every feature as of a per-token cutoff and evaluate with a temporal train/validation/test split separated by 30-day gaps; (iii) measure how far ahead of the outcome a signal appears; and (iv) score a reference group of established tokens to estimate false positives. We also estimate liquidity for concentrated-liquidity (Uniswap V3/V4) and PumpSwap pools from virtual reserves, which lets the price-impact idea behind LPI be applied beyond Uniswap V2-style pools.

## Self-review checklist

| Check | Status |
|---|---|
| One message per paragraph; first sentence states it | pass |
| Related work grouped by topic, each ending with our distinction | pass |
| Terms defined before use (AMM, LPI, zero-risk, look-ahead bias) | pass; AMM and LPI are also defined in Background |
| No number from an unverified PDF | pass: only [Mongardini26] numbers, with pages |
| No claim about our results | pass |
| Unread papers cited as if read | none; marked TODO |
| Wording: no "scam/fraud" for our outputs | pass |

## Claim–evidence map

| Claim | Evidence | Status |
|---|---|---|
| 82.89% of 707 high-return tokens show ≥ 1 of wash/LPI/anomaly | [Mongardini26] §5.4, p. 3942 (PDF image checked, `docs/READING_GUIDE.md` §1) | supported |
| 62.9% of profit-extraction tokens previously showed wash/LPI | [Mongardini26] §6.2, p. 3942 | supported |
| "Previously" follows from two consecutive windows; no per-token lead time | [Mongardini26] §5 (daily, Oct 2024–Jan 2025), §6 (hourly, Jan–Mar 2025); `docs/PAPER_NOTES_MAIN.md` PB31 | supported |
| Paper does not report false positives on legitimate growth | `docs/PAPER_NOTES_MAIN.md` PB30, PB44 | supported (re-check before final) |
| Zero-risk follows [LaMorgia23]; circular inspired by [Victor21] | [Mongardini26] §5.2.2, p. 3939 | supported |
| Descriptions of [Victor21], [LaMorgia23], [Xu19], [Cernera23], [Mazorra22], [Zhou24] | `docs/READING_GUIDE.md` §2–7 (method level only) | supported (qualitative only) |
| Our extensions (i)–(iv) and virtual reserves | `docs/PLAN.md` §4–7; `docs/FEATURES.md` §3.4 | supported as design; results needed for any claim about their effect |
