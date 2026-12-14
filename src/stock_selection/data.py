from __future__ import annotations

import re
import urllib.request
from pathlib import Path

import pandas as pd

URL = "https://fchart.stock.naver.com/sise.nhn?symbol={symbol}&timeframe=day&count={count}&requestType=0"
ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "raw" / "prices"


def _download(symbol: str, count: int) -> pd.DataFrame:
    with urllib.request.urlopen(URL.format(symbol=symbol, count=count), timeout=20) as resp:
        text = resp.read().decode("euc-kr", errors="ignore")
    rows = re.findall(r'item data="([^"]*)"', text)
    if not rows:
        raise RuntimeError(f"{symbol}: empty price data")
    df = pd.DataFrame([r.split("|") for r in rows], columns=["date", "open", "high", "low", "close", "volume"])
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
    return df.set_index("date").astype(float)


def load_prices(symbol: str, *, count: int = 800, refresh: bool = False) -> pd.DataFrame:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{symbol}.csv"
    if path.exists() and not refresh:
        return pd.read_csv(path, index_col="date", parse_dates=["date"])
    df = _download(symbol, count)
    df.to_csv(path)
    return df
