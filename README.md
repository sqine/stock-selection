# stock-selection

**19 weeks of real, graded one-stock-per-week picks (fall 2025 and spring 2026): what was done, how it performed after costs, and how much of it was skill.**

Each week of two courses (Investment Engineering, fall 2025; Financial Engineering, spring 2026) one Korean stock was recommended and graded on a fixed rule. This repository re-evaluates every pick from raw prices with transaction costs, compares it with KOSPI over the same weeks, and decomposes where the return came from. The KOSPI 200 futures GA strategy from the same course lives in [kospi200-ga-strategy](https://github.com/sqine/kospi200-ga-strategy). Every number below comes from `notebooks/` and is saved in `results/`.

## At a glance

| Step | Method | Result |
|---|---|---|
| Candidates (fall 2025) | XGBoost classifier on weekly technical features (6 weekly lags); target "top 3 / top 5% next week"; ranked by probability / (1 + 12-week volatility) | Validation AUC 0.7874 (top 3), 0.7296 (top 5%); precision above the base rate |
| Candidates (spring 2026) | Rule screeners: Keltner breakout, downside resilience, momentum and flows, pre-earnings run-up | Candidate list narrowed each week as the market changed |
| Final pick | LLM used to summarize news, catalysts and up/down scenarios; chart check; one stock chosen by hand | 19 graded weeks, 38 trades |
| Evaluation | Buy Friday open, sell Thursday close; 0.21% round-trip cost; exam weeks excluded; KOSPI over the same weeks | **+134.62%** net vs KOSPI +38.09%; Sharpe 3.54; MDD −10.70% |
| Skill check | t-test of weekly excess return; result by candidate source; best-week removal; SK hynix buy-and-hold comparison | Excess return **not significant** (p = 0.155). XGBoost-sourced weeks lagged KOSPI. Spring 2026 is mostly SK hynix in a semiconductor rally |

**Takeaway:** the headline number is large, but it rests on a few weeks and a strong market. The weekly excess return over KOSPI is positive (+3.24% per week on average) but statistically indistinguishable from zero over 19 weeks, and the systematic ML candidates were the weakest source.

## 1. Problem

Pick **one** Korean stock each week that will outperform over a one-week holding period: bought at the open of the first Friday after the submission deadline, sold at the next Thursday close. With a one-week horizon, the pick needs a near-term catalyst or momentum; one large loss can wipe out several good weeks.

## 2. Data

| Use | Source | Period |
|---|---|---|
| Picks, weeks, deadlines | Course submission records ([`configs/picks.csv`](configs/picks.csv)) | 2025-09 – 2026-06 |
| Evaluation prices | Naver Finance daily bars (adjusted); benchmark KOSPI | Same |
| ML candidate model training | pykrx weekly features for 1,089 KOSPI and KOSDAQ stocks | 2014-08 – 2025-10 |

Raw data and course documents are not committed (`.gitignore`). `src/stock_selection/data.py` re-downloads prices. Terms are labelled `2025-2` (fall 2025) and `2026-1` (spring 2026) in `results/`.

## 3. Method

```
[fall 2025]   XGBoost candidates (P(top 5% next week) / (1 + 12w vol)) ──┐
[spring 2026] rule screeners (Keltner breakout, resilience, run-up)  ─┼─> LLM summary of catalysts and scenarios -> 1 stock -> Fri open to Thu close
                                                                       ┘
```

| Step | Detail | Why |
|---|---|---|
| Candidates (fall 2025) | XGBoost classifiers for several targets (top 3, top 5%, top 30%, ≥ +4%, ≤ −4% next week), inputs = technical indicators with 6 weekly lags | Choosing one stock from the whole market by hand is impractical. A probability of being near the top next week narrows it to a few dozen. Trees capture indicator interactions without hand-built features |
| Risk adjustment | Score = probability / (1 + 12-week volatility) | At equal probability, prefer the less volatile name: with one-week holds a single large loss hurts compounding most |
| Candidates (spring 2026) | Rule screeners written with an LLM coding tool: Keltner breakout (ATR 20, EMA 20), downside resilience, momentum and flows, pre-earnings run-up | Market regime changed week to week, so conditions had to change quickly. Conditions were chosen by hand; the tool wrote the code |
| Final pick | LLM (Gemini) asked for news, catalysts and up/down scenarios; entry timing checked on the chart; one stock chosen by hand | Candidate tables contain no event information (earnings dates, policy, orders) |
| Evaluation | Friday open to Thursday close; 0.015% buy and 0.195% sell cost (commission and tax); KOSPI over the same days | The course grading rule. Two spring 2026 weeks (5 and 11) overlapped exams, were not graded, and are excluded |

**Expected before running**
- Candidate model: better than random at finding next week's top stocks (AUC > 0.5, precision above the base rate).
- Picks: beat KOSPI over the same weeks, with large week-to-week swings.
- Costs: a 0.21% round trip every week should leave a visible gap between gross and net.

## 4. Results

### 4-1. Candidate model (original notebook output, `original/2025-2_ml_candidates/analyze_dataset.ipynb`)

| Target | Validation AUC | Validation AP | Base rate |
|---|---|---|---|
| Weekly top 3 (train 486 weeks / validate 86) | 0.7874 | 0.0337 | 0.52% (1,755 / 334,704) |
| Weekly top 3 (rolling 5-fold) | 0.7726 ± 0.0234 | 0.0306 ± 0.0099 | same |
| Weekly top 5% | 0.7296 | 0.1385 | 5.09% (16,645 / 327,031) |
| Weekly return ≥ +4% | 0.6720 | 0.2663 | - |
| Weekly return ≤ −4% | 0.6862 | 0.3020 | - |

The model ranks better than chance (AUC above 0.5, average precision 6.5 times the base rate for the top-3 target and 2.7 times for top 5%). Ranking ability on the whole cross-section does not guarantee that the single stock picked from the top will win (see 4-4).

### 4-2. Performance (exam weeks excluded, net of costs, `results/weekly_summary.md`)

Every week is out-of-sample: returns are measured on prices after the pick was submitted.

| Metric | Fall 2025 (10 weeks) | Spring 2026 (9 weeks) | All (19 weeks) |
|---|---|---|---|
| Cumulative return (net) | +35.90% | +72.65% | +134.62% |
| Cumulative return (gross) | +38.78% | +75.94% | +144.18% |
| KOSPI, same weeks | +22.63% | +12.60% | +38.09% |
| Annualized volatility | 78.98% | 70.71% | 73.95% |
| Sharpe (rf = 0) | 2.36 | 4.89 | 3.54 |
| Max drawdown | −10.70% | −4.57% | −10.70% |
| Calmar | - | - | - |
| Turnover | 100% per week | 100% per week | 100% per week |
| Trades | 20 | 18 | 38 |
| Win rate | 70.00% | 55.56% | 63.16% |
| Weeks beating KOSPI | 3 / 10 | 6 / 9 | 9 / 19 |
| Out-of-sample period | 2025-09-19 – 2025-12-04 | 2026-03-20 – 2026-06-11 | - |

Annualized return and Calmar are not reported: 19 weekly observations are too few to annualize meaningfully. Costs took 9.56 percentage points off the 19-week compounded return (+144.18% gross vs +134.62% net).

### 4-3. Weekly return profile (`results/weekly_stats.csv`)

| Statistic | Fall 2025 | Spring 2026 | All |
|---|---|---|---|
| Mean weekly return | +3.59% | +6.64% | +5.03% |
| Median weekly return | +0.52% | +4.10% | +0.88% |
| Std of weekly return | 10.95% | 9.81% | 10.26% |
| Best week | +30.53% | +23.56% | +30.53% |
| Worst week | −7.08% | −2.50% | −7.08% |
| Average winning week | +6.88% | +13.25% | +9.53% |
| Average losing week | −4.10% | −1.61% | −2.68% |
| Payoff ratio (avg win / avg loss) | 1.68 | 8.21 | 3.56 |
| Mean weekly KOSPI return | +2.09% | +1.47% | +1.79% |
| **Mean weekly excess over KOSPI** | **+1.50%** | **+5.17%** | **+3.24%** |
| Excess return t-statistic | 0.49 | 1.64 | 1.48 |
| Excess return p-value (two-sided) | 0.637 | 0.140 | 0.155 |

- The mean is far above the median (+5.03% vs +0.88%): a typical week was close to flat, and a few large weeks carried the result.
- Losses were small and wins large, especially in spring 2026 (payoff ratio 8.21). Fall 2025 won 70% of weeks but beat KOSPI in only 3 of 10.
- The average excess return of +3.24% a week is economically large, but with a weekly standard deviation of 10.26% and 19 observations it cannot be distinguished from zero (p = 0.155).

### 4-4. Result by candidate source (`results/weekly_by_source.csv`)

| Source | Weeks | Cumulative net | KOSPI same weeks | Mean weekly excess | Win rate | Beat KOSPI |
|---|---|---|---|---|---|---|
| LLM only / ML ranking + LLM (fall weeks 1 – 3) | 3 | +30.60% | +7.78% | +7.66% | 67% | 2 / 3 |
| XGBoost candidates + LLM (fall weeks 4 – 10) | 7 | +4.06% | +13.78% | −1.14% | 71% | 1 / 7 |
| Rule screener + LLM (spring weeks 1 – 4) | 4 | +25.38% | +5.63% | +4.46% | 75% | 2 / 4 |
| Screener + earnings event, SK hynix (spring weeks 6 – 10) | 5 | +37.69% | +6.60% | +5.75% | 40% | 4 / 5 |

- **The systematic ML candidates were the weakest source.** In the seven XGBoost weeks the picks mostly rose but trailed the market: +4.06% against +13.78% for KOSPI, beating it once. A cross-sectional AUC of 0.73 – 0.79 did not translate into a single winning pick per week. One possible reason is the volatility penalty in the score, which favours defensive names in a rising market; this was not tested.
- The strongest fall result (POSCO Future M, +30.53%) came from an LLM-summarized buy view, not the model.
- Event-driven picks (spring) produced the best excess return, but all five are the same stock in the same rally (4-5).

### 4-5. What the result depends on (`results/weekly_concentration.csv`, `results/weekly_vs_buyhold.csv`)

**Concentration**

| | Fall 2025 | Spring 2026 |
|---|---|---|
| All weeks | +35.90% | +72.65% |
| Without the best week | +4.11% | +39.72% |
| Without the best 3 weeks | −10.04% | +2.79% |

Fall 2025 is two weeks: POSCO Future M (+30.53%) and Doosan Enerbility (+14.32%). Without them almost nothing is left.

**Market and SK hynix**

| Over 2026-05-08 – 2026-06-11 (SK hynix weeks) | Cumulative |
|---|---|
| Weekly SK hynix trading (strategy, net) | +37.69% |
| SK hynix buy and hold | +32.06% |
| KOSPI buy and hold | +5.58% |

Spring 2026 was a semiconductor-led rally: KOSPI buy-and-hold over the whole spring evaluation window (2026-03-20 – 2026-06-11) returned +33.55%. Five of the nine graded spring weeks were SK hynix, and weekly trading added +5.63 points over simply holding it. Most of the spring result is "kept holding the large-cap chip stock that was rallying".

**Sensitivity** (`results/weekly_sensitivity.csv`): including the two exam weeks (both SK hynix, +6.39% and +17.46%) lifts spring 2026 from +72.65% to +115.76%. Summing instead of compounding gives +35.87% (fall) and +59.79% (spring).

### 4-6. Trade by trade (`results/weekly_trades.csv`)

| Term | Week | Stock | Buy (Fri open) | Sell (Thu close) | Net return | KOSPI | Source |
|---|---|---|---|---|---|---|---|
| Fall 2025 | 1 | Samsung SDI | 2025-09-19 | 2025-09-25 | +1.23% | +0.29% | LLM (Gemini) market analysis |
| Fall 2025 | 2 | Samsung Electro-Mechanics | 2025-09-26 | 2025-10-02 | −1.17% | +3.16% | ML Sharpe ranking + LLM |
| Fall 2025 | 3 | POSCO Future M | 2025-10-10 | 2025-10-16 | +30.53% | +4.18% | LLM (Gemini) buy view |
| Fall 2025 | 4 | Hanil Iron & Steel | 2025-10-17 | 2025-10-23 | +0.88% | +3.02% | XGBoost candidates + LLM |
| Fall 2025 | 5 | Doosan Enerbility | 2025-10-24 | 2025-10-30 | +14.32% | +4.97% | XGBoost candidates + LLM |
| Fall 2025 | 6 | Hyundai Glovis | 2025-10-31 | 2025-11-06 | −7.08% | −1.39% | XGBoost candidates + LLM |
| Fall 2025 | 7 | Woori Financial Group | 2025-11-07 | 2025-11-13 | +0.16% | +5.22% | XGBoost candidates + LLM |
| Fall 2025 | 8 | Hyundai Motor | 2025-11-14 | 2025-11-20 | −4.06% | −1.40% | XGBoost candidates + LLM |
| Fall 2025 | 9 | Celltrion | 2025-11-21 | 2025-11-27 | +0.93% | +2.00% | XGBoost candidates + LLM |
| Fall 2025 | 10 | Dong Wha Pharm | 2025-11-28 | 2025-12-04 | +0.11% | +0.83% | XGBoost candidates + LLM |
| Spring 2026 | 1 | SeAH Steel Holdings | 2026-03-20 | 2026-03-26 | +5.39% | −6.07% | Screener (Keltner breakout) + LLM |
| Spring 2026 | 2 | SeAH Steel Holdings | 2026-03-27 | 2026-04-02 | +15.57% | −1.26% | Screener (Keltner breakout) + LLM |
| Spring 2026 | 3 | Dongsuh | 2026-04-03 | 2026-04-09 | −1.11% | +7.49% | Screener (downside resilience) + LLM |
| Spring 2026 | 4 | Samsung Electronics | 2026-04-10 | 2026-04-16 | +4.10% | +5.96% | Screener (momentum, flows, volatility) + LLM |
| Spring 2026 | 5 | SK hynix | 2026-04-17 | 2026-04-23 | +6.39% (excluded: exam week) | +3.99% | Screener + earnings event (pre-earnings run-up) |
| Spring 2026 | 6 | SK hynix | 2026-05-08 | 2026-05-14 | +23.56% | +8.53% | Screener + earnings event |
| Spring 2026 | 7 | SK hynix | 2026-05-15 | 2026-05-21 | −0.72% | −1.71% | Screener + earnings event |
| Spring 2026 | 8 | SK hynix | 2026-05-22 | 2026-05-28 | +17.62% | +3.97% | Screener + earnings event |
| Spring 2026 | 9 | SK hynix | 2026-05-29 | 2026-06-04 | −2.50% | +3.04% | Screener + earnings event |
| Spring 2026 | 10 | SK hynix | 2026-06-05 | 2026-06-11 | −2.12% | −6.72% | Screener + earnings event |
| Spring 2026 | 11 | SK hynix | 2026-06-12 | 2026-06-18 | +17.46% (excluded: exam week) | +9.68% | Screener + earnings event |

![weekly](results/figures/weekly_cumulative.png)

## 5. Limitations

- **Market regime.** Spring 2026 was a semiconductor rally (KOSPI +33.55% over the window). Event and momentum picks work well in rising markets; there is no evidence they would in a falling or flat one.
- **Small sample.** 19 weeks. The excess return is not statistically significant, and the Sharpe ratio has a very wide confidence interval.
- **Concentration.** Two weeks make the fall result; one stock makes most of the spring result.
- **Discretion.** The final pick was a human choice informed by an LLM. Target selection for the ML model and screener conditions were also chosen by hand, so the process is hard to replicate and the degrees of freedom are large.
- **Evaluation assumptions.** Pick dates come from submission deadlines and file timestamps (spring week 4, deadline 04/11 00:00, uses the Friday 04/10 open). Repeated picks of the same stock are evaluated as sell Thursday, rebuy Friday; the Thursday-close to Friday-open gap is not counted.

## 6. Reproduce

```bash
pip install -r requirements.txt
python -m pytest -q          # metric and evaluation-rule tests
bash scripts/run_all.sh      # build and execute the notebook, refreshing results/
```

Settings (costs, exam-week exclusion) are in [`configs/base.yaml`](configs/base.yaml). The original candidate-model notebooks and the spring 2026 screener code are kept unchanged in [`original/`](original/).
