// Biên dịch bằng Typst 0.15.1. Khổ Letter, hai cột 240 pt, khoảng cách 24 pt.
#let authors = ("Hồ Lê Anh Trường", "Nguyễn Xuân Trung", "Đào Xuân Trung")
#let affiliation = "University of Information Technology, VNU-HCM"
#let title = "Early Trading Signals and Price Collapses in New Token Pools"
#let subtitle = "Replicating Meme Coin Manipulation Indicators on Base, Ethereum, and Solana"
#set document(title: title + ": " + subtitle, author: authors)
#set page(paper: "us-letter", margin: (x: 54pt, y: 72pt),
  footer-descent: 23pt, footer: context align(center, counter(page).display()))
#set text(font: ("Times New Roman", "Libertinus Serif"), size: 9.96pt, lang: "en", hyphenate: true)
#set par(justify: true, first-line-indent: 10pt, leading: 5.4pt, spacing: 5.4pt)
#set heading(numbering: "1.1")
#show heading: it => {
  let main = it.level == 1
  block(width:100%, above: if main {18pt} else {14pt}, below: if main {10pt} else {7pt}, sticky:true)[
    #set par(justify:false,first-line-indent:0pt)
    #set text(weight: "bold", size: if main {14.35pt} else {11.96pt})
    #if it.numbering != none {context counter(heading).display(it.numbering); h(0.85em)}
    #it.body
  ]
}
// Đề mục chạy dòng. flush:true khi đứng ngay sau đề mục, bảng hoặc hình.
#let lead(tag, flush:false) = {v(9pt); parbreak();if not flush {h(-10pt)}; strong(tag + ".");h(0.6em)}
// Số thứ tự tài liệu theo thứ tự xuất hiện lần đầu trong bài. Sửa ở đây thì danh mục tự đổi theo.
#let refs = (mm:1, v2:2, v3:3, victor:4, lamorgia:5, gan:6, artifact:7, xu:8, cernera:9, mazorra:10,
  zhou:11, arp:12, drpc:13, blockscout:14, pump:15, gecko:16, coingecko:17, helius:18, tracker:19)
#let ref(..keys) = [\[#keys.pos().map(k => str(refs.at(k))).join(", ")\]]
#let cap(name, body) = block(width:100%, above:6pt, below:4pt)[
  #set par(first-line-indent:0pt)
  #name.#h(0.4em)#body]
#let tab(label, title, cols, ..rows) = block(width:100%, above:12pt, below:11pt, breakable:false)[
  #cap([Table #label],title)
  #set text(size:9pt)
  #set par(leading:3pt,first-line-indent:0pt)
  #table(columns:cols, inset:(x:3.4pt,y:2.1pt), stroke:none,
    align:(x,y)=>if x==0 {left} else {right},
    table.hline(stroke:0.75pt),..rows.pos(),table.hline(stroke:0.75pt))]
#let rule = table.hline(stroke:0.38pt)
#let bib(key,url,body) = block(above:9pt,below:9pt,breakable:false)[
  #set par(first-line-indent:0pt,justify:false)
  #grid(columns:(22pt,1fr), [\[#refs.at(key)\]], [#link(url)[#body]])]
// Câu hỏi nghiên cứu: nhãn đậm, thụt treo.
#let rq(tag, body) = block(width:100%, above:6pt, below:6pt)[
  #set par(first-line-indent:0pt, hanging-indent:12pt)
  #strong(tag + ".")#h(0.4em)#body]
#let doi = "https://doi.org/10.5281/zenodo.17830943"
#let main = "https://www.usenix.org/conference/usenixsecurity26/presentation/mongardini"

// Hình 1. Thiết kế: (a) một token, (b) ba tập theo lịch 2026. Ngày tính từ 01/06 (= 0).
#let design-plot = block(width:100%,breakable:false,above:12pt,below:10pt)[
  #block(width:100%,height:133pt)[
    #set text(size:8.4pt)
    #set par(first-line-indent:0pt,justify:false)
    #let box-at(dx,w,fill,body,dash:none) = place(top+left,dx:dx,dy:24pt,
      rect(width:w,height:14pt,inset:0pt,fill:fill,stroke:(thickness:.5pt,dash:dash))[#align(center+horizon)[#body]])
    #place(top+left,[*(a)* One token (not to scale)])
    #box-at(0pt,34pt,white,[created],dash:"dashed")
    #box-at(34pt,82pt,luma(215),[7 trading days])
    #box-at(116pt,122pt,white,[30 calendar days])
    #place(top+left,dx:0pt,dy:41pt,[not counted])
    #place(top+left,dx:50pt,dy:41pt,[features, screens])
    #place(top+left,dx:120pt,dy:41pt,[outcome: collapse or not])
    #place(top+left,dx:116pt,dy:13pt,line(angle:90deg,length:11pt,stroke:.8pt))
    #place(top+left,dx:119pt,dy:11pt,[cutoff $t$])
    #let x(d) = 50pt + d * 1.03pt
    #let row(i) = 77pt + i * 12pt
    #place(top+left,dy:60pt,[*(b)* Three sets, 2026])
    #place(top+left,dx:112pt,dy:61.5pt,rect(width:6pt,height:6pt,fill:black))
    #place(top+left,dx:121pt,dy:60pt,[cutoffs])
    #place(top+left,dx:156pt,dy:61.5pt,rect(width:6pt,height:6pt,fill:luma(200)))
    #place(top+left,dx:165pt,dy:60pt,[last outcomes])
    #for (i,(name,a,b,c)) in (("Training",8,43,73),("Validation",73,91,121),("Test",121,145,175)).enumerate() {
      place(top+left,dy:row(i) - 1pt,[#name])
      place(top+left,dx:x(a),dy:row(i),rect(width:x(b)-x(a),height:7pt,fill:black))
      place(top+left,dx:x(b),dy:row(i),rect(width:x(c)-x(b),height:7pt,fill:luma(200)))
    }
    #place(top+left,dx:x(0),dy:115pt,line(length:x(183)-x(0),stroke:.55pt))
    #for (d,m) in ((0,"Jun"),(30,"Jul"),(61,"Aug"),(92,"Sep"),(122,"Oct"),(153,"Nov")) {
      place(top+left,dx:x(d),dy:115pt,line(length:3pt,angle:90deg,stroke:.5pt))
      place(top+left,dx:x(d)+2pt,dy:120pt,[#m])
    }
    #place(top+left,dx:x(183),dy:115pt,line(length:3pt,angle:90deg,stroke:.5pt))
  ]
  #cap[Figure 1][Study design. (a) Each token is observed up to its cutoff $t$ and labeled from the 30 days that follow. (b) Black bars mark the cutoff dates of each set, and gray bars the 30 days in which its last outcome windows close. A set begins only after the gray bar of the previous set has ended.]]

// Hình 2. Mỗi chấm là một ngày ở một pool, trục hoành dùng thang log.
#let lpi-plot = block(width:100%,breakable:false,above:12pt,below:10pt)[
  #let points = ((44,.547118),(19,.637744),(61,.568419),(53,.572821),(18,.575911),
    (18,.602800),(18,.600891),(1270,.512236),(468,.519691),(112,.611336),
    (289,.511361),(291,.592532),(2335,.503968),(543,.517991),(136,.616568),
    (236,.576810),(348,.521695),(154,.521818),(299,.618751),(126,.572635),
    (394,.548768),(444,.520420),(125,.608713),
    (78,.688938),(128,.560499),(70,.511982),(98,.528508),(407,.532796),(828,.536754))
  #block(width:100%,height:140pt)[
    #set text(size:8.7pt)
    #let x(n) = 32pt + 60pt * calc.log(n / 2)
    #let y(f) = 14pt + (1 - f) * 168pt
    #place(top+left,dx:4pt,dy:0pt,[Buy share])
    #place(top+left,dx:x(2),dy:y(1),rect(width:x(10)-x(2),height:y(.9)-y(1),fill:luma(225)))
    #for f in (1,.9,.7,.5) {
      place(top+left,dx:0pt,dy:y(f)-3pt,box(width:27pt)[#align(right)[#calc.round(100*f)%]])
      place(top+left,dx:x(2),dy:y(f),line(length:196pt,stroke:if f==.9 {(dash:"dashed",thickness:.55pt)} else {.35pt+luma(175)}))
    }
    #for n in (2,10,100,1000,3000) {
      place(top+left,dx:x(n)-11pt,dy:112pt,box(width:22pt)[#align(center)[#n]])
      place(top+left,dx:x(n),dy:107pt,line(length:3pt,angle:90deg,stroke:.5pt))
    }
    #place(top+left,dx:x(10),dy:y(1),line(length:94pt,angle:90deg,stroke:(dash:"dashed",thickness:.55pt)))
    #place(top+left,dx:x(2),dy:y(1),line(length:94pt,angle:90deg,stroke:.55pt))
    #place(top+left,dx:x(2),dy:108pt,line(length:196pt,stroke:.55pt))
    #place(top+left,dx:36pt,dy:19pt,[verified])
    #for (i,(n,f)) in points.enumerate() {
      place(top+left,dx:x(n)-1.8pt,dy:y(f)-1.8pt,if i < 23 {circle(radius:1.8pt,fill:black,stroke:white+0.25pt)} else {square(size:3.6pt,fill:white,stroke:black+0.85pt)})
    }
    #place(top+center,dy:127pt,[Distinct addresses (log scale)])
  ]
  #cap[Figure 2][Buy share and number of distinct addresses on the 29 days flagged by the LPI screen: 23 development days (dots) and 6 test days (open squares). A day is a verified signal only inside the shaded region, where buys reach 90% of the volume and at most 10 addresses trade. Some points overlap.]]
// Hình 3. Rút từ predictions.csv theo thứ tự điểm giảm dần, một ký tự cho mỗi token test có nhãn.
#let ranked = block(width:100%, breakable:false, above:12pt, below:10pt)[
  #block(width:100%,height:60pt)[
    #set text(size:8.6pt)
    #let pos(i) = 42pt + i * 2.1pt
    #for k in (1,10,20,40,60,80,92) {
      place(top+left,dx:pos(k - 1)-6pt,dy:0pt,box(width:12pt)[#align(center)[#k]])
    }
    #place(top+left,dy:0pt,[Rank])
    #for (j, (tag,bits)) in (
       ("Return","10101001010100100100000100000000000000101000000000000000000000000000000001000000000000000000"),
       ("GB","01011101011000110100000100000000100000000000000000000000000000000000000000000000000000000000"),
       ("LR","11110000110010101100100000000000000010000000000000000000000000000000000000000000000000000000")
      ).enumerate() {
      let y = 15pt + j*15pt
      place(top+left,dy:y,[#tag])
      for (i,bit) in bits.clusters().enumerate() {
        place(top+left,dx:pos(i)-0.88pt,dy:y,rect(width:1.76pt,height:8pt,fill:if bit=="1" {black} else {luma(225)}))
      }
    }
    #for i in (5,10) {
      place(top+left,dx:pos(i)-1.05pt,dy:11pt,line(angle:90deg,length:45pt,stroke:.4pt))
    }
  ]
  #cap[Figure 3][The 92 labeled test tokens in descending order of score for the return ranking (Return), GB, and LR. A black mark is a collapse. The vertical lines follow ranks 5 and 10. A column is a rank, so the token at a given position can differ between rows.]]
// Hình 4. So sánh cặp so với lợi suất. Dữ liệu trong metrics.json của lần chạy khóa.
#let diff-plot = block(width:100%,breakable:false,above:10pt,below:10pt)[
  #block(width:100%,height:100pt)[
    #set text(size:8.8pt)
    #let x(v) = (166 + v*155)*1pt
    #for (v,l) in ((-.6,[−0.6]),(-.4,[−0.4]),(-.2,[−0.2]),(0,[0]),(.2,[+0.2]),(.4,[+0.4])) {
      place(top+left,dx:x(v),dy:0pt,line(angle:90deg,length:69pt,stroke:if v==0 {.6pt+black} else {.38pt+luma(195)}))
      place(top+left,dx:x(v)-9pt,dy:73pt,box(width:18pt)[#align(center)[#l]])
    }
    #for (i,(name,lo,mid,hi)) in (
      ("LR",-.004069,.201734,.366581),
      ("GB",-.124176,.071812,.289162),
      ("Doubling rule",-.344629,-.154124,-.026895),
      ("Scorecard",-.419912,-.174551,.041077),
      ("Weighted rules",-.551908,-.307042,-.073962)
    ).enumerate() {
      let y=7pt + i*14pt
      place(top+left,dy:y - 3pt,[#name])
      place(top+left,dx:x(lo),dy:y,line(length:x(hi)-x(lo),stroke:.9pt))
      for z in (lo,hi) {
        place(top+left,dx:x(z),dy:y - 2pt,line(angle:90deg,length:4pt,stroke:.65pt))
      }
      place(top+left,dx:x(mid)-2pt,dy:y - 2pt,circle(radius:2pt,fill:black))
    }
    #place(top+left,dx:x(-.6),dy:87pt,box(width:x(.4)-x(-.6))[#align(center)[Difference in test AP]])
  ]
  #cap[Figure 4][Test AP of each method minus the test AP of the return ranking, with paired 95% intervals. The lower limit for LR is −0.004, just to the left of zero.]]
#v(28pt)
#align(center)[
  #set par(leading:8pt,first-line-indent:0pt)
  #text(size:14.35pt,weight:"bold")[#title \ #subtitle]
  #v(16pt)
  #text(size:11.96pt)[#authors.join(h(16pt))]
  #v(1pt)
  #text(size:11.96pt, style:"italic")[#affiliation]
]
#v(24pt)
#columns(2, gutter:24pt)[
#heading(numbering:none)[Abstract]
Meme coins that surge and then collapse are often attributed to market manipulation, yet a price reversal alone does not show that the trades behind it were manipulative. We ask whether trading signals that are observable by the seventh trading day of a new token pool precede a collapse, which we define as a daily close at least 80% below the day-seven close within the next 30 days. We follow 264 new token pools on Base, Ethereum, and Solana, replicate the wash trading and liquidity-pool price inflation (LPI) indicators that Mongardini and Mei developed for meme coins, and check the days they flag against swap records. Verified signals were rare this early. Only 10 tokens showed patterns consistent with wash trading, only 1 of the 60 observed collapses was preceded by such a signal, and none of the 29 days flagged for LPI passed the swap check. On a later test set of 92 tokens with 12 observed collapses, logistic regression reached an average precision of 0.680, compared with 0.478 for ranking tokens by their past return and 0.324 for a binary price-doubling rule. The gain of the return ranking over the doubling rule was distinguishable from zero, whereas the gain of logistic regression over the return ranking was not (paired 95% interval −0.004 to 0.367). We therefore could not show that features beyond past return improve the ranking, and we caution that good performance against a price outcome is not evidence that a manipulation detector works.

= Introduction

Meme coins derive their value from community attention rather than from utility, which gives their creators and early holders a strong incentive to manufacture the appearance of demand #ref("mm"). In a study of 34,988 meme coins on four blockchains, Mongardini and Mei report at least one sign of artificial growth in 82.89% of the 707 tokens that had gained more than 100% over three months #ref("mm") (pp. 3931, 3942). This category includes concentrated ownership as well as wash trading and liquidity-pool price inflation (LPI). Moreover, 62.9% of the high-return tokens that later suffered a pump-and-dump or a rug pull had earlier shown wash trading or LPI (p. 3942). The authors argue that detecting these two patterns establishes an actionable warning window before the profit extraction (p. 3944).

This pattern was established in retrospect and conditional on the outcome. The original study selects tokens by the gain they achieved and reports how many of the tokens with a profit extraction had shown a signal. An analyst who wants a warning faces the opposite situation: the decision comes early, before it is known which tokens will rise or fall, and the relevant question is what an early signal says about a token's future. A second difficulty is that the most convenient outcome to predict, a price collapse, is not itself evidence of manipulation. In a thin pool, one early purchase can move the quoted price sharply and one later sale can undo the gain, so an analyst may correctly anticipate the reversal while having no reason to doubt either trade. Conversely, two addresses can trade the same token back and forth, which is consistent with wash trading, while the price barely moves. Price warnings and manipulation signals therefore call for different evidence, and a study that predicts collapses must keep the two apart.

We study what an analyst would have seen if the record of each token had ended at the close of its seventh trading day, which we call the _cutoff_. We sample 264 new token pools on Base, Ethereum, and Solana with cutoffs between June and October 2026 and replicate the two indicators from public data. We then ask whether observations available at the cutoff identify the tokens that collapse within the following 30 days. Because the cutoff is fixed before the outcome is known, every feature is observable at decision time and every outcome lies strictly in the future. We address four research questions.

#rq("RQ1 (replication)")[How many of the days flagged by the daily screens for wash trading and LPI are confirmed by swap records, and how does the result compare with the original study?]
#rq("RQ2 (precursors)")[How well do observations available at the cutoff rank the tokens that collapse within 30 days, and how much time separates the cutoff from the collapse?]
#rq("RQ3 (feature families)")[Which of the five feature families contribute to that ranking?]
#rq("RQ4 (false alarms)")[How often does a price-based alert point to a token with no observed collapse?]

Our study makes three contributions. First, we replicate the two indicators on a new period and on three chains, and we count the days flagged by the daily screens separately from the days confirmed by swaps. The swap check confirmed only 11 of the 20 days flagged for wash trading and none of the 29 days flagged for LPI (Section 5.1).

Second, we evaluate collapse forecasts with a temporal split and a single, locked test run, and we show how much the choice of price baseline matters. Ranking tokens by past return, instead of applying a binary doubling rule, raised average precision from 0.324 to 0.478 (difference 0.154, paired 95% interval 0.027 to 0.345). Logistic regression exceeded the return ranking by a further 0.202, but this difference was not distinguishable from zero (Section 5.2).

Third, we report the review workload that alerts imply. At the threshold fixed before the test, the model with the highest average precision flagged 25 of the 92 test tokens and captured 11 of the 12 observed collapses. Of these 12 collapses, 9 were observed within 6 days of the cutoff (Sections 5.2 and 5.4).

Taken together, past price alone already ranks the tokens that later collapse, whereas the evidence that manipulation signals precede collapses remains thin at this horizon: only 1 of the 60 observed collapses was preceded by a verified wash signal.

= Background and Related Work

#lead("Price formation in a liquidity pool",flush:true)
A price change in a liquidity pool reflects the ratio of the pool's two reserves, not the amount of money that changed hands. Consider a constant-product pool #ref("v2") that holds 100 tokens and 0.01 ETH. Ignoring fees, the product of the two reserves stays constant, so a buyer who takes 50 tokens must raise the ETH reserve to 0.02 ETH. The buyer therefore pays 0.01 ETH, an average of 0.0002 ETH per token, while the marginal price quoted afterwards is 0.0004 ETH per token, four times the starting price of 0.0001 ETH. A single small purchase thus raises the quoted price of a thin pool by 300%, which is why a price surge alone cannot be read as demand. In a concentrated-liquidity pool #ref("v3"), the same reasoning holds only within one price range, because the available liquidity changes when a trade crosses a range boundary.

#lead("Wash trading")
Victor and Weintraud #ref("victor") study wash trading on two decentralized exchanges with limit order books. La Morgia et al. #ref("lamorgia") treat wash trading in NFT markets as a zero-risk position, and one of their confirmation tests requires that a group of connected accounts ends with a zero balance. Mongardini and Mei adapt this idea for one of their three wash trading criteria #ref("mm"). In an automated market maker, however, every trade is made against the pool, which makes the relationship between the addresses behind successive trades harder to establish. Gan et al. #ref("gan") address this problem by linking potentially related addresses through their Ether transfers. Our replication follows the daily indicators of Mongardini and Mei and their public artifact #ref("mm", "artifact"). Like the original, it can observe that an address bought and sold similar amounts in a pool, but it cannot tell who controls the other addresses.

#lead("Rug pulls and price collapses")
Prior work identifies harmful events with evidence that we do not have. Xu and Livshits #ref("xu") study pump-and-dump schemes organized through public announcements, which document coordination independently of the price series. Cernera et al. #ref("cernera") show that about 60% of the tokens on Ethereum and BNB Smart Chain are active for less than one day and describe one-day rug pulls. Mazorra et al. #ref("mazorra") label scam tokens on Uniswap and train machine-learning models to detect potential rug pulls before they occur, and Zhou et al. #ref("zhou") expose rug-pull risks in the transfer logic of token contracts. In contrast, we have no independent record of coordination or intent for our tokens, and we do not analyze contract code. Our outcome is therefore a measurable loss in closing price, and we use the trading indicators only to identify transactions that deserve examination.

#lead("Temporal evaluation")
A forecast looks more accurate than it would have been if it uses facts that became available only after the decision time; Arp et al. #ref("arp") discuss this source of temporal bias in security research. We therefore fix an observation boundary for each token and report separately what is observable before and after it.

= Dataset

Figure 1 summarizes the design: each token is observed up to its cutoff and labeled from the 30 days that follow, and 30-day gaps separate the cutoffs of the training, validation, and test sets.

#design-plot

== Token discovery and cutoff

We built the sample from pool creation records, because a list of tokens that are still trading would omit precisely the tokens that have already collapsed (survivorship bias). On Ethereum and Base, we read the pool creation logs of the exchange factories through dRPC and Blockscout #ref("drpc", "blockscout")\; on Base, we sampled 20 creation dates to stay within the request quota. On Solana, we followed the tokens that migrated from pump.fun to PumpSwap #ref("pump"). The unit that we observe is therefore a new token pool. Creation records cannot tell us whether a token belongs to a meme community, so the sample rests on indirect criteria. On Ethereum and Base, the token contract had to be at most seven days old when its pool was created. On Solana, the criterion is the migration from pump.fun, where the pool is created at migration and thus later than the token itself. We kept one pool per token, the first one encountered in a seeded random order, and count tokens in the rest of the paper.

#tab(1,[Selection on the three chains across all three sets. The first row counts pools and all other rows count tokens. The last two rows cover the development set (training and validation) only.],(1fr,auto,auto,auto),
  [Stage],[Base],[Ethereum],[Solana],rule,
  [Discovered pools],[58,890],[40,151],[74,094],
  [Screened],[30,259],[10,638],[10,000],
  [Cutoff in a study period],[281],[224],[2,836],
  [Met activity floor],[31],[78],[878],
  [Selected],[31],[78],[155],rule,
  [Development set],[26],[41],[104],
  [With usable swap records],[26],[40],[104])

Table 1 reports how many candidates remained after each step. The candidates outnumbered what we could check on every chain, so we processed them in a seeded random order up to a ceiling per chain. On Ethereum and Base, we first discarded tokens whose contract was more than seven days older than the pool and then used Swap logs to discard pools that certainly had fewer than seven trading days. Only the remaining 388 tokens on Base and 1,758 on Ethereum required a request for daily candles to the rate-limited price service. On Solana, we requested candles for 9,777 of the 10,000 screened tokens; the other 223 had pools created before June 10, 2026, close to the start of the 180 days of history that the service provides. We raised the ceiling from an initial 5,000 tokens on each chain when too few tokens proved eligible, always continuing in the same random order; on Solana, we did so after a first validation run (Section 3.2).

We collected daily prices and trading volumes from GeckoTerminal and CoinGecko #ref("gecko", "coingecko") in November and December 2026. For each token, we counted the UTC days after the day on which its pool was created that had a positive closing price and positive volume. The cutoff $t$ is the close of the seventh such trading day, and every prediction in this paper is made at that moment. We chose seven days because our features use seven-day windows and the swap collection covers the seven days before the cutoff. An earlier cutoff would leave these windows incomplete, whereas a later one would exclude more of the tokens that disappear early. Because days without a candle are not counted, the cutoff of 21 of the 264 tokens fell more than seven calendar days after the creation day, at most 15 days. The candle of the creation day itself is excluded from this count but not from the data, since the daily screens still use it as the reference for the following day (Section 5.1).

We further required an average daily volume of at least USD 1,000 over the seven calendar days ending at $t$, counting a day without a candle as zero volume. We added this activity floor because, in a pilot on Solana, most candidates had already lost at least 80% of their value before the cutoff, so the outcome would have described tokens that were already inactive. Appendix B reports the number of eligible tokens at floors of USD 100 and USD 10,000.

== Sample groups

We divided the selected tokens into three groups, two of which hold the new tokens. Group B was filled first: in the random order, each eligible token entered group B, regardless of its price gain, until a quota per chain and per set was reached. Once that quota was full, the following eligible tokens entered group A if their close at the cutoff was at least twice the close of their first full trading day, again up to a quota. We sampled group A separately because the original study concerns high-return tokens. Some tokens in group B also doubled, so the tokens with large gains are found in both groups.

Group C is a reference group of established meme tokens. We drew it from CoinGecko's meme categories and required an established pool, an adequate trading history, a market capitalization of at least USD 1 million, and liquidity of at least USD 50,000. Because the last two quantities are observable only at collection time, training on group C would introduce information from after the cutoff. We therefore use group C only to measure how often a system trained on new tokens raises alerts on established ones. CoinGecko's classification applies to group C only and does not establish that the tokens of groups A and B are meme coins.

The sample grew once during the study. After a first validation run on 186 tokens, we enlarged the sample to reach a target of 300 tokens. We kept the original 186 and added the next 114 eligible tokens to group B in the existing random order, none of which met the group A threshold. Further screening on Solana then yielded 11 additional group A tokens. The final sample contains 264 new tokens (groups A and B) and 47 reference tokens (group C), for a total of 311. On Base and Ethereum, it comprises every eligible token that we screened (31 and 78), whereas on Solana it is a subset (155 of 878). Groups A and B together are thus not a simple random sample of the eligible tokens: on Solana, only 2 of the 119 group B tokens had doubled, against 43 of the 878 eligible tokens. Shares computed on the sample, such as the collapse rate, are therefore not market-wide rates. Because we enlarged the sample after seeing validation results, we treat all validation comparisons as exploratory and base our conclusions on the test set.

== Outcome and temporal split

We label a token as a _collapse_ if a daily close during the 30 days after the cutoff is at least 80% below the close at the cutoff. With $P_d$ denoting the close on day $d$ and $D_t$ the days in $(t,t+30]$ that have a candle, the condition is
$ min_(d in D_t) P_d <= 0.20 P_t. $
A later recovery does not undo a collapse, whereas a fall and recovery within a single day escapes this definition altogether. We set the horizon and the threshold in the study plan, before collecting the sample. In the daily prices of the original study's artifact #ref("artifact"), a 14-day horizon produced too few collapses to evaluate. A 60-day horizon, in turn, did not fit with two equally long gaps into the 180 days of history that the price service provides. Appendix B reports the counts at thresholds of 70% and 90%.

The label also counts a rug-pull proxy from Mongardini and Mei #ref("mm") (p. 3942) and their code #ref("artifact"). The proxy requires that the close falls by more than 99% in one day and that each of the following two days has less than 1% of the volume of that day. If either of the two days is missing, the proxy cannot be confirmed. In our data the proxy added no positive, since every positive token also met the price condition; we therefore call every positive a collapse and date it by the first close at or below the threshold.

A negative label means that no collapse was observed, not that none occurred. Only 16 of the 92 labeled test tokens and 42 of the 168 labeled development tokens have a close on all 30 follow-up days (Table 2). The median token has 16 such days in the test set and 22 in the development set. Among the 80 negative test tokens, 65 lack at least one follow-up day, and 14 have a candle on at most 7 days. A day without a candle may reflect a lack of trades or a gap in the provider's records, and we cannot distinguish the two. Section 5.2 reports how the results change when prolonged silence is counted as a collapse.

#tab(2,[New tokens by cutoff date in 2026. Labeled tokens have at least one close during follow-up and enter the prediction metrics. Full counts the labeled tokens with a close on all 30 follow-up days.],(1fr,auto,auto,auto,auto,auto),
  [Set],[Cutoffs (UTC)],[Tokens],[Labeled],[Collapses],[Full],rule,
  [Training],[Jun 9–Jul 13],[123],[120],[37],[32],
  [Validation],[Aug 13–30],[48],[48],[11],[10],
  [Test],[Sep 30–Oct 23],[93],[92],[12],[16])

We split the tokens by cutoff date (Figure 1b). Training cutoffs run from June 9 to July 13, so the last training outcome window closed on August 12, and validation cutoffs begin on the next day. The same 30-day gap separates validation from test; consequently, no outcome window of one set overlaps the cutoffs of the next. Enforcing the two gaps excluded 1,026 screened tokens whose cutoffs fell inside them. We refer to the training and validation sets together as the _development set_. No label exists for 3 training tokens and 1 test token (group B, Ethereum), which had no close during follow-up; they remain in the counts of early signals for RQ1 but are excluded from the prediction metrics.

= Method

== Replicating the two indicators

Both indicators of Mongardini and Mei work in two stages: a _screen_ on daily candles flags candidate days, and a _swap check_ confirms or rejects each flagged day. We keep the two stages apart throughout. A flagged day has passed the screen, and a _verified signal_ has also passed the swap check.

For the screens, we computed each token's daily return and its growth in volume relative to the preceding UTC day. When the preceding day had no candle, we skipped the comparison; when it had a candle with zero volume, any positive volume counted as unbounded growth. We state this rule explicitly because the two situations look alike in a sparse price series but lead to different numbers of flagged days.

For the swap check, we collected the swaps of each token's pool over the seven days before the cutoff. We read backwards from the cutoff up to a cap of at most 50,000 swaps per pool, so a truncated history loses its earliest days and not the days next to the cutoff. A flagged day is _verifiable_ if it lies in this seven-day window, if its swaps were collected for the entire UTC day, and, on Ethereum and Base, if at most 5% of the pool's Swap logs could not be decoded. Of the 171 development tokens, 170 have usable swap records; the remaining one was excluded because about half of its Swap logs could not be decoded. For 4 further tokens, all on Solana, the collection stopped before the start of the window, 2 at the cap of 50,000 swaps and 2 at a limit of 300,000 transactions. This leaves 166 tokens with complete trading features.

#lead("Wash trading")
The screen flags a day whose volume grew by more than 500%, that is, to more than six times the volume of the previous day, while the absolute price return stayed below 5% #ref("mm") (p. 3939). A verifiable flagged day becomes a verified signal if it meets at least one of three criteria.

The _imbalance criterion_ captures an address that buys and sells nearly equal amounts. For each address that traded in both directions, we sum the quote asset spent on purchases, $B$, and received from sales, $S$, and, following the authors' code #ref("artifact"), require
$ abs(B-S)/(B+S) <= 0.02. $
An address that spends 51 units and receives 49 lies exactly on this boundary. Breaking even in the quote asset, however, says little about fees or about the inventory that the address still holds.

The _two-sided volume criterion_ requires that addresses that traded in both directions account for at least 99% of the day's volume. The original paper calls this quantity circular volume, although the calculation measures only the share of two-sided addresses and cannot trace a token through a cycle of addresses. The _recurrence criterion_ requires that the same address appears on every verifiable flagged day of a token, and we apply it only to tokens with at least two such days.

#lead("LPI")
The screen flags a day on which the price more than doubled while the volume grew by at most 20% or stayed below USD 1,000 #ref("mm") (p. 3941). The swap check then requires both that buys account for at least 90% of the day's swap volume and that at most 10 distinct addresses traded on that day.

#lead("Deviations from the original")
We departed from the authors' implementation in three ways. First, we used the inclusive share thresholds as stated in the paper. Second, we omitted a filter that appears only in the artifact's query code and discards days with more than 50 distinct trading addresses before the search for recurrent addresses #ref("artifact"), because the paper does not describe it. Third, we measured swap amounts in each pool's quote asset instead of USD, because USD weights can shift the shares when the quote asset itself changes price during the day.

== Baselines, risk scores, and fitted models

We compare six methods, all of which use only observations available at the cutoff.

The two price baselines use the token's return from its first full trading day to the cutoff, $P_t \/ P_1 - 1$, where $P_1$ is the close of that day. The _doubling rule_ raises an alert when this return exceeds 100%, and the _return ranking_ orders the tokens by the return itself. Comparing the two baselines shows how much information a binary rule discards by treating every gain above 100% alike. Comparing a fitted model with the return ranking, and not only with the doubling rule, shows what the model adds beyond past return.

The two risk scores are designed to be explainable. The _weighted rules_ assign a fixed weight to each of 11 flags and report the share of the total weight that is triggered, on a scale from 0 to 100. We set the flags and their weights before looking at validation results (Table 7 in Appendix A). The _scorecard_ learns its points instead: we selected flags on the fitting data, converted the coefficients of a regularized logistic fit into integer points, and clipped the sum to the range 0–100. To raise a high alert, the scorecard additionally requires a positive contribution from a behavioral flag, that is, a flag based on holders, liquidity, or trades and not on price. Section 6 explains why this requirement prevented every high alert.

The fitted models use 42 candidate features in five families, each computed from data up to the cutoff. _Price and volume_ (12 features) covers returns, drawdown, volatility, and the number of days flagged by each screen. _Trading activity_ (10) covers the concentration of volume among addresses, two-sided trading, and the number of verified signal days. _Holder concentration_ (8) covers the supply shares of the largest holders. _Liquidity_ (4) covers turnover and the estimated price impact of a USD 100 purchase. _Creator behavior_ (8) covers the creator's deployment history, transfers, and sales. One candidate, the number of verified LPI days, is zero for every development token and was therefore dropped, which leaves 41 features.

Not every family is available for every token. We reconstructed holdings from transfer logs on Ethereum and Base and from Helius and Solana Tracker histories on Solana #ref("helius", "tracker"). In the development set, holder features are available for 24 of the 26 tokens on Base, 33 of the 41 on Ethereum, and 83 of the 104 on Solana, and liquidity features for 167 of the 171 tokens. In the test set, 86 of the 93 tokens have holder features, 90 have complete trading features, and 90 have liquidity features. Coverage also differs within a family: 2 holder features and 4 creator features are unavailable for every Solana token. We imputed missing values with the column median of the fitting data, which for these 6 features comes from Ethereum and Base alone, and added an indicator that is set only when an entire family is missing. An address in these features is not a person: it may be a router, and one trader may control several addresses.

We fitted logistic regression (LR) and gradient boosting (GB) and refer to them together as the _fitted models_. Their hyperparameters were fixed in advance and not tuned, because the sample is too small for a reliable search (Appendix A). We first fitted both models on the 120 labeled training tokens and evaluated them on the 48 validation tokens. Before running the test, we froze the feature list, the transformations, the model settings, and the procedure for choosing thresholds. For the primary test results, we then refitted both models on all 168 labeled development tokens, and a sensitivity analysis keeps the fit on the training set alone (Appendix B).

Each fitted model raises an alert at the threshold that maximizes F1 on out-of-fold predictions. To obtain these predictions, we divided the fitting data into three blocks ordered by cutoff, fitted the model on two blocks, and predicted the third, rotating the held-out block. In this step, later tokens can inform the predictions for earlier ones, but only within the fitting data, since every test cutoff lies after the last day used for a fitting label.

== Evaluation

We compare rankings by average precision (AP), which averages the precision at each score threshold, weighted by the increase in recall at that threshold; AP is high when the collapses are concentrated at the top of the ranking. We also report precision at 5 and at 10 (P\@5 and P\@10), the share of collapses among the first 5 and the first 10 tokens, averaged over ties at the boundary. For the alerts, we report precision and recall at the thresholds fixed before the test.

To quantify uncertainty, we resampled the tokens of the evaluated set 1,000 times with replacement, using the same draws for all methods and discarding draws without a collapse. We report the 2.5th and 97.5th percentiles of AP and of the paired difference in AP between two methods. These intervals reflect the sampling of evaluation tokens only, because the fitted models are held fixed. We specified in advance that we would claim an advantage over the return ranking only if the entire paired 95% interval lies above zero.

For the timing, we count the UTC days from the cutoff to the first close at or below the threshold of each collapse. For a token with a verified signal, we also count the days from its first signal to that close. This second interval includes days before the cutoff, when no alert could yet have been raised, so only the part after the cutoff is time in which an analyst could act. This analysis is descriptive.

= Results

== RQ1: Verified signals before the cutoff

Verified signals were rare in the first week: among the 264 new tokens, 10 had a day consistent with wash trading and none had a verified LPI day. Table 3 follows the flagged days through each stage, separately for the 171 development tokens and the 93 test tokens, and includes the 4 tokens without a label.

#tab(3,[Flagged days at each stage of the two indicators in the development (D) and test (T) sets. A token can contribute several days. A day without swap coverage stops at the second row.],(1fr,auto,auto,auto,auto),
  [Stage],[Wash D],[Wash T],[LPI D],[LPI T],rule,
  [Tokens with a flagged day],[12],[7],[20],[6],
  [Flagged days],[13],[7],[23],[6],
  [Verifiable days],[12],[7],[23],[6],
  [Verified signal days],[6],[5],[0],[0],
  [Tokens with a verified signal],[5],[5],[0],[0])

#lead("Wash trading",flush:true)
The screen flagged 20 days, of which 19 were verifiable; the swap check confirmed 11 of them, in 10 tokens, and rejected 8. The remaining day, on Base, lay outside the collected swaps and is unresolved. In the development set, 4 days met the imbalance criterion and 2 met the recurrence criterion. In the test set, 3 days met the imbalance criterion and 3 met the two-sided volume criterion; because 1 day met both, the check confirmed 5 distinct days in 5 tokens. These counts depend strongly on the screen: raising the required volume growth from 300% to 500% to 1,000% reduces the number of tokens with a verified signal from 15 to 10 to 6.

The precursor question has two directions, and both give a weak answer. Of the 10 tokens with a verified wash signal, all in group B, 1 later collapsed: 1 of the 5 in the development set and none of the 5 in the test set. Conversely, only 1 of the 60 observed collapses was preceded by a verified wash signal, 1 of 48 in the development set and none of the 12 in the test set. For that single token, in the training set, the first signal appeared 3 days before the cutoff and 20 days before the collapse, which left 17 days after the cutoff. One observation gives no basis for estimating a typical warning time. Nor can the share of 1 in 60 be compared with the 62.9% of the original study, because the two studies differ in sampling frame, observation window, and target event.

#lead("LPI")
No flagged day came close to passing the swap check (Figure 2). Across the 29 flagged days, the highest buy share was 68.9%, on a day with 78 distinct addresses, and even the day with the fewest addresses had 18. Every flagged day therefore failed both conditions, and lowering the required buy share from 90% to 80% would still confirm none. For 7 of the 29 days, the reference candle of the screen is that of the creation day, which covers only part of a day; without these days the screen would flag 22 days, and still none would be verified.

#lpi-plot

#lead("Comparison with the original study",flush:true)
Two differences in design make the absence of verified LPI days unsurprising. First, the original study found LPI mostly in older tokens, whereas we stop at the seventh trading day. Its median time to manipulation was 209 days after token creation, and only 2 tokens were affected within their first month #ref("mm") (p. 3941). Second, 71 of the 72 verified LPI days in the authors' artifact have a daily volume below USD 1,000 #ref("artifact"), whereas our activity floor admits only tokens that average at least USD 1,000 per day. Only 1 of our 29 flagged days had a volume below USD 1,000, and their median volume was about USD 44,000. The absence of verified LPI days may thus reflect our selection and should not be read as evidence that LPI is rare.

Mongardini and Mei report wash signals in 287 of their 707 high-return tokens and LPI in 40, with 12 tokens showing both #ref("mm") (p. 3942). By our count, 315 of the 707 tokens (44.6%) therefore show at least one of the two signals; their broader figure of 586 tokens also includes other anomaly indicators. Our group A contains 44 tokens, and 11 tokens in group B also gained more than 100% by the cutoff. None of these 55 tokens had a verified wash or LPI signal.

The two results are not directly comparable, however. We select on a gain that was realized by an early cutoff and stop observing on that day. A token that doubles later, or that develops a pattern of repeated trading later in its life, therefore enters the original counts but not ours. These differences in observation period and sampling rule preclude reading the gap as a change in the market.

_Answer to RQ1._ The daily screens overstate the signals: the swap check confirmed 11 of the 19 verifiable wash days and no LPI day. These shares describe agreement with the swap criteria, not precision against human judgment, and only 1 observed collapse followed a verified signal.

== RQ2: Ranking future collapses

Of the 92 labeled test tokens, 12 collapsed (13.0%): 6 of the 17 in group A and 6 of the 75 in group B. By chain, 1 of 5 tokens collapsed on Base, 5 of 36 on Ethereum, and 6 of 51 on Solana. With so few collapses, we report the per-chain counts for description only. Table 4 gives the main comparison.

#tab(4,[Average precision (AP) on the validation and test sets, with the 95% interval, P\@5, and P\@10 on the test set. The validation models were fitted on the 120 labeled training tokens and the test models on all 168 labeled development tokens.],(1fr,auto,auto,auto,auto,auto),
  [Method],[Val.],[Test],[95% interval],[P\@5],[P\@10],rule,
  [Doubling rule],[.455],[.324],[.133–.548],[.421],[.421],
  [Return ranking],[.801],[.478],[.244–.754],[.600],[.500],rule,
  [Weighted rules],[.190],[.171],[.082–.397],[.267],[.307],
  [Scorecard],[.519],[.304],[.121–.553],[.450],[.433],
  [LR],[.819],[.680],[.414–.890],[.800],[.600],
  [GB],[.887],[.550],[.334–.867],[.600],[.600])

LR ranked the collapses best at the top of the list. Of its first 5 tokens, 4 collapsed, against 3 for GB and for the return ranking, and its first 10 tokens contained 6 collapses, as did GB's, against 5 for the return ranking (Figure 3). LR placed 4 collapses in its first 4 positions, which carried considerable weight in its AP of 0.680. All 12 collapses appear by rank 37 for LR and by rank 33 for GB, whereas the return ranking leaves 1 collapse at rank 74. The validation set had not separated the methods in this way: there, GB and the return ranking each placed 5 collapses in their first 5 positions, although the two lists shared only 2 tokens. These positions are retrospective, however, because they rank all 92 tokens together. The 5 tokens at the top of the LR ranking have 5 different cutoff dates among the 24 of the test set, so an analyst working day by day could not have compared them. The alerts at fixed thresholds in Section 5.4 are closer to how decisions would be made.

#ranked

Despite its highest AP, the advantage of LR over the return ranking is not established. The difference in test AP was +0.202 for LR (paired 95% interval −0.004 to +0.367) and +0.072 for GB (−0.124 to +0.289). Since both intervals include zero (Figure 4), our criterion for claiming an advantage is not met. These values also depend on how missing days are treated. When 14 consecutive days without a candle count as a collapse, a further 6 test tokens become positive, for a total of 18 of 92. AP then falls from 0.680 to 0.560 for LR and from 0.550 to 0.483 for GB (Table 8 in Appendix B).

#diff-plot

The choice of price baseline changes this picture considerably. Under the doubling rule, all 19 tokens that gained more than 100% tie for first place, and 8 of them collapsed. Ordering the tokens by the size of their gain breaks this tie and raises AP by 0.154 (95% interval 0.027 to 0.345). Against the doubling rule, LR and GB gain 0.356 and 0.226, so a comparison with that rule alone would overstate what the additional data contribute.

The collapses were observed soon after the cutoff. In the test set, the first close at or below the threshold came a median of 4.5 days after the cutoff. Of the 12 collapses, 9 were observed by day 6 and the other 3 on days 17, 20, and 25 (Figure 5 in Appendix A). The median was 4 days for the 11 collapses that LR flagged, 8 of which were observed by day 6, and 5 days for the 9 that GB flagged. In the development set, it had been 9 days across 48 collapses. These intervals describe price collapses after the cutoff and are not a warning time of the wash signals. Because we observe daily closes only and some days have no candle, they can also overstate the time to the first crossing of the threshold.

_Answer to RQ2._ Observations at the cutoff rank the tokens that later collapse, but we could not show that the fitted models improve on the return ranking. Most observed collapses left less than a week for review.

== RQ3: Contribution of feature families

No feature family made a clearly established contribution. Table 5 reports the change in test AP when one family is omitted and the model is refitted. Omitting the holder family produced the largest decrease for both models. For GB, the AP fell from 0.550 to 0.470 and the interval for the change excludes zero, whereas for LR the decrease was larger but its interval includes zero.

#tab(5,[Change in test AP after omitting one feature family and refitting. Brackets give paired 95% intervals. A negative value means that the omission reduced AP.],(1fr,auto,auto),
  [Family omitted],[LR],[GB],rule,
  [Price and volume],[+.046],[+.024],
  [],[\[−.076, +.198\]],[\[−.143, +.131\]],rule,
  [Trading activity],[−.036],[+.061],
  [],[\[−.152, +.083\]],[\[−.050, +.129\]],rule,
  [Holder concentration],[−.117],[−.080],
  [],[\[−.302, +.059\]],[\[−.170, −.009\]],rule,
  [Liquidity],[−.004],[+.010],
  [],[\[−.042, +.036\]],[\[−.086, +.092\]],rule,
  [Creator behavior],[−.042],[+.025],
  [],[\[−.114, +.015\]],[\[−.030, +.097\]])

The GB interval for the holder family is the only one of the 10 intervals that excludes zero, and the intervals are not corrected for multiple comparisons. The order of the families was also unstable across periods, since on the validation set the largest decrease had come from omitting price and volume. Models restricted to the holder family alone reached an AP of 0.709 (LR) and 0.753 (GB), but neither difference from the full model excludes zero (−0.168 to 0.210 and −0.037 to 0.341). An omission test, moreover, also removes the missingness pattern of a family (Section 4.2) and does not isolate a causal contribution. We therefore regard the holder result as a hypothesis for new data and did not use any of these values to reselect a model.

_Answer to RQ3._ Holder concentration is the only family whose omission measurably lowered test AP, and only for GB. The evidence is too weak to rank the families.

== RQ4: False alarms

The doubling rule sent the analyst to 11 tokens with no observed collapse. These tokens are 57.9% of its 19 alerts and 13.8% of the 80 tokens without an observed collapse (Table 6). For 4 of the 11, at least one follow-up day is missing, so a collapse on an unobserved day cannot be excluded. Both shares describe errors against the price outcome, and neither tells us whether the trading behind an alert was legitimate.

#tab(6,[Alerts on the test set at the thresholds fixed before the test. TP, FP, FN, and TN count true positives, false positives, false negatives, and true negatives. The doubling rule and the return ranking raise the same alerts at their decision boundary.],(1fr,auto,auto,auto,auto,auto,auto),
  [Method],[TP],[FP],[FN],[TN],[Precision],[Recall],rule,
  [Doubling rule],[8],[11],[4],[69],[.421],[.667],
  [Weighted rules],[5],[43],[7],[37],[.104],[.417],
  [Scorecard],[0],[0],[12],[80],[—],[.000],
  [LR],[11],[14],[1],[66],[.440],[.917],
  [GB],[9],[8],[3],[72],[.529],[.750])

Replacing GB with LR required 8 more reviews and captured 2 additional collapses. LR raised 25 alerts and caught 11 of the 12 observed collapses, whereas GB raised 17 alerts and caught 9. The 13 alerts shared by both models contained 9 collapses; the 12 alerts raised only by LR added 2 more, and the 4 raised only by GB added none. One collapse escaped both models. The two risk scores, in contrast, did not produce usable alerts. The weighted rules flagged 48 of the 92 tokens with a precision of 10.4%, and for 17 of these 48 alerts no flag outside the price and volume family was triggered; 16 of them rest on the drawdown flag alone. The scorecard raised no high alert at all (Section 6).

On established tokens, reduced models raised alerts on most of group C. None of the 33 group C tokens with cutoffs in the development period had an observed collapse, and only 1 triggered the doubling rule. Because only the price and volume family and the trading activity family are available for group C, we fitted separate models on the training set with these two families. These models flagged 24 of the 33 tokens (LR) and 30 of the 33 (GB), and the corresponding weighted rules flagged 8. This comparison does not test the primary models, which were not applied to group C; the remaining 14 group C tokens have cutoffs within the dates of the test set and were not scored. Since group C was selected using market conditions at collection time, the result is limited to these 33 tokens.

_Answer to RQ4._ More than half of the doubling rule's alerts pointed to tokens with no observed collapse. The fitted models captured more collapses at a similar or higher precision, at a workload of 17 to 25 reviews among 92 tokens.

= Discussion

The return ranking is a strong baseline because past return and the outcome share a reference point, the price at the cutoff. Past return rises with the ratio of the cutoff price to the first close, and the outcome depends on the ratio of a later close to the cutoff price. An unusually high cutoff price therefore makes the first ratio large and the second small. A plain reversal, with no manipulation at all, is thus enough to make the ranking correct. For this reason, forecasting a collapse is a weak test of a manipulation indicator.

The results for RQ2 and RQ3 answer different questions. Ranking by past return uses one number, whereas omitting the price and volume family removes 12 features from a model that keeps the other four families. This omission did not lower test AP (+0.046 for LR and +0.024 for GB; Table 5). The families may carry overlapping information, so the others may compensate when one is removed; with only 12 collapses, our data cannot identify the mechanism. We therefore read the ablation as showing that the families cannot be separated in a sample of this size, not that price history is unimportant.

Both explainable risk scores failed for reasons that are visible in their definitions (Table 7 in Appendix A). In the scorecard, the points learned from the 168 development tokens gave 53 points to a return above 100% and 47 points to a day flagged by the LPI screen. These two price-based flags alone could thus exhaust the 100-point scale. The only two behavioral flags that the selection retained, high price impact and low liquidity, received −35 and −60 points. Because a high alert requires a positive contribution from a behavioral flag, no combination of flags could produce one, and the 2 test tokens that reached the high threshold of 95 were blocked. That threshold was itself uninformative, since no candidate threshold achieved a positive F1 on the fitting data. In the weighted rules, the high threshold selected on the fitting data was 10, below the fixed medium threshold of 20; since the high threshold is checked first, no token could fall into the medium band. We report both failures as they occurred, because altering either score after inspecting the test results would require a new test set.

= Limitations

#lead("Label coverage",flush:true)
A single low close establishes a collapse, but missing days make it impossible to rule one out: 65 of the 80 negative test tokens lack at least one follow-up day (Section 3.3). The analysis that counts 14 days of silence as a collapse lowers the AP of LR from 0.680 to 0.560 (Section 5.2), so the results are sensitive to how inactive tokens are treated. We did not exclude tokens with missing days, because doing so after the test would amount to selecting a result.

#lead("Sample and period")
The share of collapses fell from 37 of 120 in the training set to 11 of 48 in the validation set and 12 of 92 in the test set. Solana, moreover, contributed 36 of the 48 validation tokens and 51 of the 92 test tokens. Because chain composition, activity, and prevalence all changed, AP values are not comparable across periods; our main comparisons therefore use the same 92 test tokens for every method. The sample is not a random sample of the eligible tokens and was enlarged once after we had seen validation results (Section 3.2), although the test outcomes were withheld until the protocol and the inputs had been frozen. We also did not verify that the sampled tokens are meme coins, so the results describe new token pools selected by indirect criteria. Finally, the evaluation is retrospective: the rankings pool all cutoff dates of a set, and resampling tokens cannot account for a market shock that affects many tokens on the same day.

#lead("Data coverage")
One pool per token, the first encountered and not necessarily the most liquid, can miss trading on other venues. The caps on swap collection truncate the history of the most active pools, and the Solana sample covers only tokens that migrated from pump.fun to PumpSwap. Moreover, tokens that stopped trading before their seventh trading day or fell below the activity floor are outside the sample, so our results do not describe the earliest failures.

#lead("Manual validation")
The precision of the two indicators against human judgment is not yet known. The project includes a manual review of 73 stratified cases (flagged cases, near misses, and controls), drawn from the development data before the sample was enlarged. Two reviewers inspect swaps, liquidity changes, and alternative explanations such as arbitrage and public listings. Each reviewer receives 51 cases, 29 of which are shared so that agreement can be measured with Cohen's $kappa$, and revisits 10 after at least three days. Because this review was incomplete at the time of writing, we report neither inter-reviewer agreement nor the precision of the indicators, and the precision values in Table 6 refer to the price outcome only. Once complete, the review can support the interpretation of the reviewed cases but cannot confirm the test predictions, and with no verified LPI day the precision of the LPI swap check cannot be estimated at all.

= Ethical Considerations

The study used public records only. We made no trades, sent no transactions, and did not attempt to link addresses to real-world identities. We report aggregate results and name no token, because two-sided trading can also result from market making or arbitrage. A signal in this paper therefore indicates a pattern that is consistent with manipulation and is not a finding of fraud. AI tools assisted with programming, organizing evidence, and drafting the manuscript, whereas the case judgments in the manual review are made by the human reviewers.

= Conclusion

We asked whether trading signals that are observable by the seventh trading day of a new token pool precede a collapse. For the two manipulation indicators that we replicated, the evidence at this horizon is too thin to say. Only 10 of the 264 tokens had a verified wash signal, only 1 of the 60 observed collapses was preceded by one, and no day flagged for LPI passed the swap check. The LPI result may partly reflect our selection of active tokens. Past price, in contrast, ranked the tokens that later collapsed. At the threshold fixed before the test, logistic regression flagged 25 of the 92 test tokens and captured 11 of the 12 observed collapses. Its advantage in average precision over a ranking by past return, however, was not distinguishable from zero, and no feature family made an established contribution. Review time is short, because 9 of the 12 collapses were observed within 6 days of the cutoff.

Two lessons follow for work on early warnings. First, a fitted model should be compared with a ranking by past return and not only with a binary rule such as the doubling rule, because a binary rule discards information that the price already contains. Second, good performance against a price outcome does not establish the accuracy of a manipulation detector. Establishing it requires behavioral evidence, which in our study awaits the completion of the manual review. Longer observation windows and complete outcome coverage are the most direct ways to test whether verified signals become informative later in a token's life.

#heading(numbering:none)[Acknowledgments]
We thank Blockscout for providing two months of complimentary Builder access for collecting Ethereum and Base records.

#heading(numbering:none)[References]
#bib("mm",main)[A. M. Mongardini and A. Mei, “A Midsummer Meme's Dream: Investigating Market Manipulations in the Meme Coin Ecosystem,” _USENIX Security_, pp. 3931–3949, 2026.]
#bib("v2","https://app.uniswap.org/whitepaper.pdf")[H. Adams, N. Zinsmeister, and D. Robinson, “Uniswap v2 Core,” technical white paper, March 2020.]
#bib("v3","https://uniswap.org/whitepaper-v3.pdf")[H. Adams, N. Zinsmeister, M. Salem, R. Keefer, and D. Robinson, “Uniswap v3 Core,” technical white paper, March 2021.]
#bib("victor","https://doi.org/10.1145/3442381.3449824")[F. Victor and A. M. Weintraud, “Detecting and Quantifying Wash Trading on Decentralized Cryptocurrency Exchanges,” _The Web Conference_, 2021.]
#bib("lamorgia","https://arxiv.org/abs/2212.01225")[M. La Morgia, A. Mei, A. M. Mongardini, and E. N. Nemmi, “A Game of NFTs: Characterizing NFT Wash Trading in the Ethereum Blockchain,” _IEEE ICDCS_, pp. 13–24, 2023.]
#bib("gan","https://doi.org/10.1145/3689631")[R. Gan, L. Wang, L. Xue, and X. Lin, “Exposing Stealthy Wash Trading on Automated Market Maker Exchanges,” _ACM Transactions on Internet Technology_, 24(4), 2024.]
#bib("artifact",doi)[A. M. Mongardini and A. Mei, code and dataset for \[#refs.mm\], Zenodo, 2025. doi 10.5281/zenodo.17830943.]
#bib("xu","https://www.usenix.org/conference/usenixsecurity19/presentation/xu-jiahua")[J. Xu and B. Livshits, “The Anatomy of a Cryptocurrency Pump-and-Dump Scheme,” _USENIX Security_, pp. 1609–1625, 2019.]
#bib("cernera","https://www.usenix.org/conference/usenixsecurity23/presentation/cernera")[F. Cernera, M. La Morgia, A. Mei, and F. Sassi, “Token Spammers, Rug Pulls, and Sniper Bots: An Analysis of the Ecosystem of Tokens in Ethereum and in the Binance Smart Chain (BNB),” _USENIX Security_, pp. 3349–3366, 2023.]
#bib("mazorra","https://doi.org/10.3390/math10060949")[B. Mazorra, V. Adan, and V. Daza, “Do Not Rug on Me: Leveraging Machine Learning Techniques for Automated Scam Detection,” _Mathematics_, 10(6), 949, 2022.]
#bib("zhou","https://doi.org/10.1145/3639477.3639722")[Y. Zhou, J. Sun, F. Ma, Y. Chen, Z. Yan, and Y. Jiang, “Stop Pulling my Rug: Exposing Rug Pull Risks in Crypto Token to Investors,” _ICSE-SEIP_, pp. 228–239, 2024.]
#bib("arp","https://www.usenix.org/conference/usenixsecurity22/presentation/arp")[D. Arp et al., “Dos and Don'ts of Machine Learning in Computer Security,” _USENIX Security_, pp. 3971–3988, 2022.]
#bib("drpc","https://drpc.org/")[dRPC, blockchain RPC infrastructure, drpc.org, 2026.]
#bib("blockscout","https://docs.blockscout.com/")[Blockscout, blockchain explorer documentation, docs.blockscout.com, 2026.]
#bib("pump","https://github.com/pump-fun/pump-public-docs")[pump.fun, PumpSwap program documentation, pump-public-docs, 2026.]
#bib("gecko","https://www.geckoterminal.com/dex-api")[GeckoTerminal, DEX API for developers, geckoterminal.com/dex-api, 2026.]
#bib("coingecko","https://www.coingecko.com/en/api")[CoinGecko, CoinGecko API, coingecko.com/en/api, 2026.]
#bib("helius","https://www.helius.dev/docs")[Helius, Solana RPC and API documentation, helius.dev/docs, 2026.]
#bib("tracker","https://docs.solanatracker.io/")[Solana Tracker, data API documentation, docs.solanatracker.io, 2026.]

#heading(numbering:none)[A #h(0.5em) Reproducibility]
#lead("Data collection",flush:true)
We collected the first set of daily candles up to November 11, 2026. Because the outcome windows of 34 test tokens extended beyond that date, we added a second collection for November 12–22 before freezing the protocol; where the two collections overlap, the first takes precedence. The second collection added candles for 24 of the 34 tokens, and we left the remaining gaps unfilled. No training or validation label changed.

#lead("Preprocessing and models")
The sampling seed was 20261112. Within each fitting set, we capped price impact and turnover at their 95th percentiles and applied a signed log transformation to features whose absolute skewness exceeded 2. Standardized inputs were clipped at five standard deviations.

LR used an L2 penalty with $C=0.3$. Each GB model used 100 trees of depth 2, a learning rate of 0.05, an 80% subsample, and at least 3 observations per leaf, and we averaged the probabilities of 20 models with seeds 101–120. These settings were fixed without tuning. The primary alert thresholds, 0.3233 for LR and 0.3501 for GB, were selected on the 168 development tokens and therefore independently of the test outcomes.

#lead("Test run")
The protocol and the inputs were frozen on December 10, 2026, and the single test run took place on January 1, 2027, with Python 3.11.16, pandas 3.1.1, NumPy 2.4.6, and scikit-learn 1.9.1. The run manifest records the hashes of the 23 frozen files. The list of frozen files and the coverage check are under version control, whereas the predictions and metrics are stored locally, with their SHA-256 hashes recorded in the project's test report.

#tab(7,[Flags of the two risk scores: fixed weights of the weighted rules (11 flags, sum 100) and points learned by the scorecard (6 flags) on the 168 development tokens. A dash marks a flag that a score does not use.],(1fr,auto,auto),
  [Flag],[Weight],[Points],rule,
  [Top-10 holders > 30% of supply],[15],[—],
  [New addresses in top 10 > 30%],[10],[—],
  [Verified wash signal day],[15],[—],
  [Verified LPI signal day],[10],[—],
  [Day flagged by wash screen],[5],[−2],
  [Day flagged by LPI screen],[5],[+47],
  [Drawdown ≥ 80% before cutoff],[15],[−35],
  [USD 100 buy moves price > 10%],[10],[−35],
  [Liquidity < USD 5,000],[5],[−60],
  [Creator sold > 5% of supply to pool],[5],[—],
  [Creator > 5% of 7-day sell volume],[5],[—],
  [Return > 100%],[—],[+53])

#lead("Timing of collapses",flush:true)
Figure 5 shows that the test collapses cluster in the first week, with none between day 6 and day 17. A one-week horizon would nevertheless have missed 3 of the 12 collapses.

#block(width:100%,breakable:false,above:11pt)[
  #block(width:100%,height:78pt)[
    #set text(size:8.8pt)
    #let x(d) = 6pt + d * 7.6pt
    #place(top+left,dx:6pt,dy:0pt,rect(width:57pt,height:43pt,fill:luma(232)))
    #place(top+left,dx:6pt,dy:43pt,line(length:228pt,stroke:.6pt))
    #for (day,count) in ((2,2),(3,3),(4,1),(5,1),(6,2),(17,1),(20,1),(25,1)) {
      for row in range(count) {
        place(top+left,dx:x(day)-2.7pt,dy:34pt - row*8pt,circle(radius:2.7pt,fill:black))
      }
    }
    #for d in (0,7,14,21,30) {
      place(top+left,dx:x(d),dy:43pt,line(length:3pt,angle:90deg,stroke:.5pt))
      place(top+left,dx:x(d)-6pt,dy:49pt,box(width:12pt)[#align(center)[#d]])
    }
    #place(top+center,dy:65pt,[Days since the cutoff])
    #place(top+left,dx:11pt,dy:4pt,[First week])
  ]
  #cap[Figure 5][Each dot marks the first daily close of one test token at or below 20% of its cutoff close. Of the 12 collapses, 9 occurred in the shaded first week.]]

#heading(numbering:none)[B #h(0.5em) Additional Results]
#tab(8,[Test AP under three prespecified checks. Train fit: models fitted on the 120 labeled training tokens only. Group B: primary models evaluated on the 75 group B tokens. Gap: 14 consecutive days without a candle also count as a collapse.],(1fr,auto,auto,auto),
  [Method],[Train fit],[Group B],[Gap],rule,
  [Collapses / tokens],[12/92],[6/75],[18/92],rule,
  [Doubling rule],[.324],[.387],[.296],
  [Return ranking],[.478],[.487],[.466],
  [Weighted rules],[.171],[.148],[.218],
  [Scorecard],[.304],[.303],[.286],
  [LR],[.657],[.678],[.560],
  [GB],[.583],[.861],[.483])

#lead("Group B",flush:true)
Within group B alone, GB ranked the 6 collapses best (AP 0.861, 95% interval 0.552 to 1.000). Because so few collapses make this estimate imprecise, the primary comparisons use groups A and B together.

#lead("Probability estimates")
Both models overestimated the risk on the test set: the mean predicted probability was 25.1% for LR and 18.0% for GB, against an observed collapse rate of 13.0%. The Brier scores (mean squared errors of the probabilities) were 0.099 and 0.078. LR thus ranked the collapses better, whereas GB made the smaller probability errors.

#lead("Activity floor")
Across the three sets, 987 screened tokens cleared the floor of USD 1,000 in average daily volume, whereas 1,543 would clear a floor of USD 100 and 536 a floor of USD 10,000. All model comparisons use the original sample.

#lead("Collapse threshold")
At thresholds of 70%, 80%, and 90%, the test set contains 18, 12, and 9 collapses among its 92 labeled tokens, the training set 45, 37, and 20 among 120, and the validation set 14, 11, and 6 among 48. We inspected these counts only after the test run and kept the 80% definition and the fitted thresholds unchanged.
]
