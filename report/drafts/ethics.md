# Draft — Ethical Considerations (non-results)

> Drafted 2026-12-03 [claude, second session]; mandatory section per `docs/WRITING_GUIDE.md` §5 (not covered by the skill). Statements describe how the project was run. Each one is traceable to `AGENTS.md`, `CLAUDE.md`, `docs/PLAN.md`, or the collector code; see the map at the end. Paragraph roles are in HTML comments; remove them in the final version.

## Mini-outline

1. Data: public, read-only, no human subjects, no deanonymization.
2. Responsible collection: rate limits, caching, credentials, provider credit.
3. Interpretation: outputs are risk signals; price surges are never labels; manual checks before naming examples.
4. Dual use and disclosure: what we publish and what we withhold.

## Draft text

### Ethical Considerations

<!-- role: opening — data scope -->
**Data and privacy.** This project uses only publicly available blockchain data and public market data: pool-creation logs, swap and transfer events, transactions, and OHLCV candles. We did not send transactions, interact with any smart contract, or create, promote, or trade any token. The study involves no human subjects. A "trader" in our analysis is a blockchain address, not a person: one person may control many addresses, and one address may be a bot, a router, or a relayer. We made no attempt to link addresses to real-world identities, and our manual checks on block explorers look only at on-chain behaviour.

<!-- role: collection practice -->
**Responsible collection.** All API access goes through a client that caches responses, retries with exponential back-off, and enforces a per-provider rate limit, so no request loop is unbounded. Before every full collection run, we first tested on a few tokens. Raw responses are stored unchanged and compressed. Every derived table is rebuilt by a script, so any number in this report can be traced to the stored responses. API keys are kept in a local environment file excluded from version control. Data access on Base was provided through a Builder-tier key granted by Blockscout, which we acknowledge here; this support did not influence the analysis.
<!-- TODO: move the Blockscout acknowledgment to the Acknowledgments section if the template has one (PLAN §6, sửa 18/11 requires crediting Blockscout). -->

<!-- role: interpretation -->
**Interpreting outputs.** Our indicators and risk scores are *risk signals*, not findings of fraud. A sharp price increase is used only as a screening filter or as context, never as a label. The outcome label (a confirmed rug-pull pattern or a ≥ 80% drawdown within 30 days) describes what happened to the price; a market-wide decline can produce it without any manipulation. Every alert we present must include at least one behavioural signal (wallet, pool, or trade level) and a link to the public transaction. Before any token is named as an example in this report, it is checked manually on a block explorer, and the text uses wording such as "consistent with wash trading". Established tokens that our detector scores as high risk are checked manually as well; if no behavioural signal is found, they are reported as false positives, not as suspects.

<!-- role: dual use -->
**Dual use and disclosure.** As [Mongardini26] notes in its ethics section, describing detection rules can help manipulators evade them. Our rules are re-implementations of already published heuristics. We release code and aggregate results. We do not publish lists of addresses labelled as manipulators. Token addresses appear only for examples that passed manual review, together with the evidence used.
<!-- TODO: confirm with the team which artefacts (code, aggregate tables, example links) will be public, and align this paragraph. -->

## Self-review checklist

| Check | Status |
|---|---|
| Every practice claimed is actually followed in the repo | pass (map below); re-check the "manual check before naming" rule when examples are chosen (10–17/12) |
| Wording: "risk signal", no "scam/fraud" | pass |
| No result of this project | pass |

## Claim–evidence map

| Claim | Evidence | Status |
|---|---|---|
| Public, read-only data; no transactions or contract interaction; no deanonymization | `AGENTS.md` §1; `CLAUDE.md` §5 | supported |
| Cache, retry with exponential back-off, rate limit; small-sample trial before full runs | `src/memecoin/collect/http.py` (`HttpClient`: cache, `max_attempts`, back-off `2^(n+1)` capped at 60 s, `Retry-After`); `docs/COLLECTOR_RUNBOOK.md`. Note: retry is hand-written, not the `tenacity` library named in `CLAUDE.md` §5 | supported |
| Raw data immutable and compressed; derived tables rebuilt by script | `CLAUDE.md` §5; `src/memecoin/collect/raw_store.py`; `docs/LOG.md` 2026-12-01 | supported |
| Keys not committed | `.env.example`, `CLAUDE.md` §5 | supported |
| Blockscout Builder key for Base | `docs/PLAN.md` §6 (sửa 18/11) | supported |
| Manual check before naming examples; group C high scores checked by hand | `docs/PLAN.md` §4.1 (sửa 20/11), `AGENTS.md` §11–12 | planned; becomes supported after 10–17/12 |
