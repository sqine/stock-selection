from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"

SETUP = r'''import sys, yaml
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from scipy import stats
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30)
CFG = yaml.safe_load(open(ROOT / "configs/base.yaml"))
RES = ROOT / "results"; (RES / "figures").mkdir(parents=True, exist_ok=True)'''


def md(s):
    return nbf.v4.new_markdown_cell(s)


def code(s):
    return nbf.v4.new_code_cell(s)


def weekly():
    cells = [
        md("""# 01. Weekly stock picks (Investment Engineering 2025 fall, Financial Engineering 2026 spring)

- One stock was recommended each week as coursework. Grading rule: **buy at the open of the first Friday after the submission deadline, sell at the next Thursday close**.
- Picks, weeks and deadlines are taken from the course submission records and file names (`configs/picks.csv`).
- Weeks whose holding period overlapped midterm or final exams were not graded and are excluded (2026 spring weeks 5 and 11).
- Prices: Naver Finance daily bars (adjusted). Costs: 0.015% on buys, 0.195% on sells (commission and transaction tax)."""),
        code(SETUP + "\n" + r'''from stock_selection.data import load_prices
from stock_selection.backtest import evaluate_picks
from stock_selection import metrics as M
W = CFG["weekly_picks"]
picks = pd.read_csv(ROOT / W["picks_file"], dtype={"ticker": str}, parse_dates=["ref_date"])
picks[["semester", "week", "ref_date", "ticker", "name", "candidate_source", "exam_overlap"]]'''),
        md("## 1. Trade by trade"),
        code(r'''trades_all = evaluate_picks(picks, load_prices, buy_cost=W["costs"]["buy"], sell_cost=W["costs"]["sell"], benchmark=W["benchmark"])
trades_all = trades_all.merge(picks[["semester", "week", "candidate_source"]], on=["semester", "week"], how="left", suffixes=("", "_p"))
if "candidate_source_p" in trades_all: trades_all = trades_all.drop(columns="candidate_source_p")
trades = trades_all[~trades_all["exam_overlap"]].reset_index(drop=True) if W["exclude_exam_weeks"] else trades_all
cols = ["semester", "week", "name", "buy_date", "buy_price", "sell_date", "sell_price", "gross_return", "net_return", "benchmark_return", "exam_overlap"]
trades_all[cols].to_csv(RES / "weekly_trades.csv", index=False)
trades_all[cols].style.format({"buy_price": "{:,.0f}", "sell_price": "{:,.0f}", "gross_return": "{:+.2%}", "net_return": "{:+.2%}", "benchmark_return": "{:+.2%}"})'''),
        md("## 2. Performance by semester (exam weeks excluded)"),
        code(r'''def col(g):
    turn = M.turnover(pd.DataFrame(np.tile([[1.0], [0.0]], (len(g), 1)), columns=["pos"]))
    s = M.summary(g["net_return"].reset_index(drop=True), W["periods_per_year"], benchmark=g["benchmark_return"],
                  n_trades=2 * len(g), turnover_per_rebal=turn, rf_annual=W["rf_annual"])
    s["Cumulative return (gross)"] = M.cumulative_return(g["gross_return"])
    s["Out-of-sample period"] = f'{g["buy_date"].min()} – {g["sell_date"].max()}'
    return s
table = {f"{k} ({len(g)} weeks)": col(g) for k, g in trades.groupby("semester")}
table[f"All ({len(trades)} weeks)"] = col(trades)
md_table = M.to_markdown(table)
(RES / "weekly_summary.md").write_text(md_table + "\n")
print(md_table)'''),
        md("## 3. Weekly return statistics and excess return over KOSPI"),
        code(r'''def wstats(g):
    r, b = g["net_return"].to_numpy(), g["benchmark_return"].to_numpy()
    ex = r - b
    t, p = stats.ttest_1samp(ex, 0.0)
    win, loss = r[r > 0], r[r <= 0]
    return {"weeks": len(r), "mean weekly return": r.mean(), "median weekly return": np.median(r), "std weekly return": r.std(ddof=1),
            "best week": r.max(), "worst week": r.min(), "average win": win.mean() if len(win) else np.nan,
            "average loss": loss.mean() if len(loss) else np.nan,
            "payoff ratio (avg win / |avg loss|)": win.mean() / abs(loss.mean()) if len(win) and len(loss) else np.nan,
            "mean KOSPI weekly return": b.mean(), "mean weekly excess return": ex.mean(), "excess return t-stat": t, "excess return p-value (two-sided)": p}
ws = pd.DataFrame({**{k: wstats(g) for k, g in trades.groupby("semester")}, "All": wstats(trades)})
ws.to_csv(RES / "weekly_stats.csv")
ws.round(4)'''),
        md("## 4. By how the pick was sourced"),
        code(r'''def source_group(s):
    if s.startswith("XGBoost"): return "XGBoost candidates + LLM"
    if "earnings" in s: return "Screener + earnings event (SK hynix)"
    if s.startswith("Screener"): return "Screener + LLM"
    return "LLM only / ML ranking + LLM"
trades["source_group"] = trades["candidate_source"].map(source_group)
bys = trades.groupby("source_group", sort=False).apply(lambda g: pd.Series({
    "weeks": len(g), "cumulative net return": M.cumulative_return(g["net_return"]), "KOSPI same weeks": M.cumulative_return(g["benchmark_return"]),
    "mean weekly excess": (g["net_return"] - g["benchmark_return"]).mean(), "win rate": (g["net_return"] > 0).mean(),
    "weeks beating KOSPI": int((g["net_return"] > g["benchmark_return"]).sum())}))
bys.to_csv(RES / "weekly_by_source.csv")
bys.round(4)'''),
        md("""## 5. What the result depends on

- In 2026 spring, 5 of 9 graded weeks were SK hynix. Compare with simply holding SK hynix and KOSPI over the same span.
- Check how much is left after removing the best weeks (concentration)."""),
        code(r'''def contrib(g, top=3):
    r = g.sort_values("net_return", ascending=False)["net_return"]
    return {"all weeks": M.cumulative_return(g["net_return"]),
            f"without best {top} weeks": M.cumulative_return(r.iloc[top:]),
            "without best week": M.cumulative_return(r.iloc[1:])}
conc = pd.DataFrame({k: contrib(g) for k, g in trades.groupby("semester")})

g26 = trades[trades["semester"] == "2026-1"]
hx = g26[g26["ticker"] == "000660"]
px = load_prices("000660"); kospi = load_prices("KOSPI")
d0, d1 = pd.Timestamp(hx["buy_date"].min()), pd.Timestamp(hx["sell_date"].max())
bh = {"SK hynix weekly trading (strategy, net)": M.cumulative_return(hx["net_return"]),
      "SK hynix buy and hold (same span)": px.at[d1, "close"] / px.at[d0, "open"] - 1,
      "KOSPI buy and hold (same span)": kospi.at[d1, "close"] / kospi.at[d0, "open"] - 1}
s0, s1 = pd.Timestamp(g26["buy_date"].min()), pd.Timestamp(g26["sell_date"].max())
bh["KOSPI buy and hold (whole 2026 spring window)"] = kospi.at[s1, "close"] / kospi.at[s0, "open"] - 1
print(f"SK hynix span: {d0.date()} – {d1.date()}")
display(conc.style.format("{:+.2%}"), pd.Series(bh).to_frame("cumulative").style.format("{:+.2%}"))
conc.to_csv(RES / "weekly_concentration.csv"); pd.Series(bh, name="cumulative").to_csv(RES / "weekly_vs_buyhold.csv")'''),
        md("## 6. Sensitivity: including exam weeks, simple sum"),
        code(r'''rows = {}
for k, g in trades_all.groupby("semester"):
    ex = g[~g["exam_overlap"]]
    rows[k] = {"exam weeks excluded (main result)": M.cumulative_return(ex["net_return"]),
               "exam weeks included": M.cumulative_return(g["net_return"]),
               "simple sum (excluded)": ex["net_return"].sum()}
sens = pd.DataFrame(rows)
sens.to_csv(RES / "weekly_sensitivity.csv")
sens.style.format("{:+.2%}")'''),
        md("## 7. Figure"),
        code(r'''fig, axes = plt.subplots(2, 2, figsize=(13, 8), gridspec_kw={"height_ratios": [1.2, 1]})
for j, (k, g) in enumerate(trades.groupby("semester")):
    x = np.arange(1, len(g) + 1)
    ax = axes[0, j]
    ax.plot(x, (1 + g["net_return"]).cumprod().values - 1, marker="o", label="picks (net of costs)")
    ax.plot(x, (1 + g["benchmark_return"]).cumprod().values - 1, marker="s", label="KOSPI (same weeks)")
    ax.set_title(f"{k}: cumulative return"); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.grid(alpha=.3); ax.legend(fontsize=9)
    ax = axes[1, j]
    ax.bar(x - .2, g["net_return"], .4, label="pick")
    ax.bar(x + .2, g["benchmark_return"], .4, label="KOSPI")
    ax.set_xticks(x); ax.set_xticklabels(g["name"], rotation=60, ha="right", fontsize=8)
    ax.axhline(0, color="k", lw=.8); ax.set_title(f"{k}: weekly return")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}")); ax.grid(alpha=.3, axis="y"); ax.legend(fontsize=8)
plt.tight_layout(); plt.savefig(RES / "figures/weekly_cumulative.png", dpi=150); plt.show()'''),
    ]
    return cells


def main():
    NB.mkdir(exist_ok=True)
    for name, cells in [("01_weekly_picks.ipynb", weekly())]:
        nb = nbf.v4.new_notebook(); nb.cells = cells
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        nbf.write(nb, NB / name)
        print("wrote", NB / name)


if __name__ == "__main__":
    main()
