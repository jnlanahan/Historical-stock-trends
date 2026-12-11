"""Stock returns after each annual report, from Tiingo end-of-day prices.

    python -m hst.prices

Needs TIINGO_API_KEY. Raw prices stay in data/raw/prices (never committed);
only returns measured against the market go to data/derived/returns.parquet.
Companies are fetched in a fixed random order, so if the plan's monthly symbol
limit stops a run part-way, what has been fetched is still a fair sample.
"""
from __future__ import annotations

import gzip
import io
import os
import re
import time
import zipfile

import numpy as np
import pandas as pd
import requests

from . import config, sec

TICKER_LIST = "https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip"
API = "https://api.tiingo.com/tiingo/daily/{ticker}/prices"
DIR = config.RAW / "prices"
MARKET = "SPY"
START = "2012-06-01"
# Trading days. "1w" starts at the last close before the report was public (the
# reaction); the others start at the first close after it (what followed).
HORIZONS = {"1w": 5, "3m": 63, "6m": 126, "12m": 252}
PATH_MONTHS = range(-12, 13)  # monthly points from a year before the report to a year after
PATH_COLS = [f"p{k:+d}" for k in PATH_MONTHS]
_xsd = re.compile(r"^([a-z][a-z0-9]*)-\d{8}\.xsd$")


class Limit(RuntimeError):
    """The price service refused further requests under the plan's limits."""


def listings() -> pd.DataFrame:
    """Every US-dollar stock Tiingo has prices for, including ones that stopped trading."""
    r = requests.get(TICKER_LIST, timeout=120)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        t = pd.read_csv(z.open(z.namelist()[0]), keep_default_na=False, dtype=str)
    t = t[(t.assetType == "Stock") & (t.priceCurrency == "USD") & (t.startDate != "")]
    return t.assign(startDate=pd.to_datetime(t.startDate), endDate=pd.to_datetime(t.endDate))


def pick(listing: pd.DataFrame, ticker: str, on: pd.Timestamp):
    """The listing of this ticker that was trading on the given day, if any.
    Tickers get reused, so the date decides which company it was."""
    m = listing[(listing.ticker == ticker.upper()) & (listing.startDate <= on) & (listing.endDate >= on)]
    return None if m.empty else m.sort_values("startDate").iloc[0]


def filed_ticker(cik: int, accession: str) -> str | None:
    """Filers name their XBRL files ticker-date, so an old 10-K still carries the
    ticker of a company that no longer trades."""
    url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/index.json"
    try:
        items = sec.get_json(url)["directory"]["item"]
    except (sec.SecError, KeyError, ValueError):
        return None
    for it in items:
        m = _xsd.match(it["name"].lower())
        if m:
            return m.group(1).upper()
    return None


def ticker_map(sample: pd.DataFrame, fy: pd.DataFrame, listing: pd.DataFrame) -> pd.DataFrame:
    """One row per stock listing that carried a company's shares. A company can
    have more than one: new shares after a bankruptcy, or a changed ticker."""
    trading_now = listing.endDate.max() - pd.Timedelta(days=7)
    rows = []
    for c in sample.itertuples():
        f = fy[fy.cik == c.cik].sort_values("acceptance")
        if f.empty:
            continue
        segs = []
        # Skip preferred-share tickers such as CTA-PB.
        current = next((x.strip() for x in str(c.tickers).split(",") if "-P" not in x), "") if isinstance(c.tickers, str) else ""
        # Today's ticker only counts for the listing trading today: the same letters
        # on an older date can be another company (VAL was Valspar until 2017).
        hit = pick(listing, current, trading_now) if current else None
        if hit is not None:
            segs.append({"ticker": hit.ticker, "start": hit.startDate, "end": hit.endDate, "how": "sec"})
        # For 10-Ks no listing covers yet, use the ticker in the 10-K itself, which
        # must have been trading on the day that 10-K was filed. Try the earliest
        # such 10-K, then the latest; stop after two misses in a row.
        tried, misses = set(), 0
        while misses < 2 and len(tried) < 6:
            todo = f[[not any(g["start"] <= d <= g["end"] for g in segs) for d in f["day"]]]
            todo = todo[~todo.accessionNumber.isin(tried)]
            if todo.empty:
                break
            filing = todo.iloc[0 if misses == 0 else -1]
            tried.add(filing["accessionNumber"])
            cand = filed_ticker(c.cik, filing["accessionNumber"])
            hit = pick(listing, cand, filing["day"]) if cand else None
            if hit is None:
                misses += 1
                continue
            misses = 0
            segs.append({"ticker": hit.ticker, "start": hit.startDate, "end": hit.endDate,
                         "how": f"10-K filed {filing['day']:%Y}"})
        rows += [{"cik": c.cik, "name": c.name, **g} for g in segs] or [{"cik": c.cik, "name": c.name, "ticker": None}]
    return pd.DataFrame(rows)


def fetch(ticker: str, start: str, end: str, token: str, deadline: float) -> str | None:
    """Daily prices as CSV text, or None if Tiingo has nothing under this ticker."""
    while True:
        r = requests.get(API.format(ticker=ticker), timeout=60,
                         params={"startDate": start, "endDate": end, "format": "csv"},
                         headers={"Authorization": f"Token {token}"})
        msg = r.text[:200].replace("\n", " ")
        # Tiingo reports its limits in the message, sometimes with a normal 200 status.
        if r.status_code == 429 or "allocation" in msg or "run over" in msg:
            # An hourly limit clears by waiting; a daily or monthly one does not.
            if "hour" in msg.lower() and "month" not in msg.lower() and time.time() + 660 < deadline:
                print(f"  hourly limit reached, waiting 10 minutes ({msg[:80]})", flush=True)
                time.sleep(600)
                continue
            raise Limit(msg)
        if r.status_code != 200 or "adjClose" not in r.text[:300]:
            print(f"  {ticker}: no prices ({r.status_code} {msg[:80]})", flush=True)
            return None
        return r.text


def closes(csv_text: str) -> pd.Series:
    d = pd.read_csv(io.StringIO(csv_text), usecols=["date", "adjClose"])
    return pd.Series(d.adjClose.values, index=pd.to_datetime(d.date.str[:10])).dropna()


def on_calendar(px: pd.Series, cal: pd.DatetimeIndex) -> np.ndarray:
    """Closes on the market's trading days, carried over gaps, blank after the last price."""
    s = px.reindex(cal)
    if s.notna().any():
        last = np.flatnonzero(s.notna().values)[-1]
        s = s.ffill()
        s.iloc[last + 1:] = np.nan
    return s.values


def _excess(s: np.ndarray, m: np.ndarray, base: int, end: int, listed_to: int):
    """Stock return minus market return from base to end, and whether the stock
    stopped trading in between."""
    if base < 0 or end >= len(m) or np.isnan(s[base]):
        return np.nan, False
    if not np.isnan(s[end]):
        return s[end] / s[base] - m[end] / m[base], False
    if listed_to >= end:  # prices missing although still listed: unknown, not a delisting
        return np.nan, False
    # Stopped trading inside the window: take the last price, then earn the market.
    last = np.flatnonzero(~np.isnan(s[base:end + 1]))[-1] + base
    return s[last] / s[base] * m[end] / m[last] - m[end] / m[base], True


def price_path(s: np.ndarray, m: np.ndarray, anchor: int, listed_to: int) -> list | None:
    """Stock return minus market return, cumulative from 12 months before the
    report (anchor is the last close before it) to 12 months after, one point a
    month. None unless the whole two years can be measured."""
    start = anchor - 252
    if start < 0 or anchor + 252 >= len(m) or np.isnan(s[anchor]):
        return None
    out = [_excess(s, m, start, anchor + 21 * k, listed_to)[0] for k in PATH_MONTHS]
    return None if np.isnan(out).any() else out


def window_returns(s: np.ndarray, m: np.ndarray, cal: pd.DatetimeIndex, acceptance: pd.Timestamp, listed_to: int) -> dict:
    et = acceptance.tz_convert("America/New_York")
    day = et.tz_localize(None).normalize()
    # A report accepted after the 4pm close could first be traded on the next day.
    after = int(cal.searchsorted(day, side="right" if et.hour >= 16 else "left"))
    out = {}
    for name, n in HORIZONS.items():
        base = after - 1 if name == "1w" else after
        out[f"xret_{name}"], gone = _excess(s, m, base, base + n, listed_to)
        if name == "12m":
            out["delisted_12m"] = gone
    out.update(zip(PATH_COLS, price_path(s, m, after - 1, listed_to) or [np.nan] * len(PATH_COLS)))
    return out


def _cache(cik, ticker, start):
    return DIR / f"{cik}_{ticker}_{pd.Timestamp(start):%Y%m%d}.csv.gz"


def main() -> None:
    token = os.environ.get("TIINGO_API_KEY", "").strip()
    if not token:
        print("TIINGO_API_KEY is not set; skipping stock prices")
        return
    DIR.mkdir(parents=True, exist_ok=True)
    max_new = int(os.environ.get("PRICE_MAX_NEW", "495"))
    deadline = time.time() + 60 * int(os.environ.get("PRICE_MINUTES", "180"))
    fy = pd.read_parquet(config.DERIVED / "firm_years.parquet", columns=["cik", "accessionNumber", "acceptance"])
    fy["acceptance"] = pd.to_datetime(fy["acceptance"], utc=True)
    fy["day"] = fy["acceptance"].dt.tz_localize(None).dt.normalize()
    sample = pd.read_csv(config.DERIVED / "sample.csv")
    today = f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d}"

    old = config.DERIVED / "ticker_map.csv"
    if old.exists():  # price files were first named by company alone; add the listing they hold
        for o in pd.read_csv(old).dropna(subset=["ticker"]).itertuples():
            if (DIR / f"{o.cik}.csv.gz").exists():
                (DIR / f"{o.cik}.csv.gz").rename(_cache(o.cik, o.ticker, o.start))
    for p in DIR.glob("*.csv.gz"):  # empty files left when a monthly limit was mistaken for "no prices"
        if p.stat().st_size < 100:
            p.unlink()
    tmap = ticker_map(sample, fy, listings())
    tmap.to_csv(config.DERIVED / "ticker_map.csv", index=False)
    matched = tmap[tmap.ticker.notna()]
    log = [f"# Stock prices {today}", "",
           f"- Companies matched to a ticker: {matched.cik.nunique()} of {tmap.cik.nunique()}",
           f"- Stock listings to fetch (some companies have two): {len(matched)}",
           f"- Listings found from the ticker in an old 10-K: {int((matched.how != 'sec').sum())}"]

    stop = None
    market = DIR / f"{MARKET}.csv.gz"
    if not market.exists():
        try:
            market.write_bytes(gzip.compress(fetch(MARKET, START, today, token, deadline).encode()))
        except Limit as e:
            stop = str(e)
    new = 0
    # A fixed random order of companies, so a part-finished download is a fair sample.
    rank = {c: i for i, c in enumerate(pd.Series(sorted(matched.cik.unique())).sample(frac=1, random_state=config.SAMPLE_SEED))}
    order = matched.assign(rank=matched.cik.map(rank)).sort_values(["rank", "start"])
    for c in order.itertuples():
        if _cache(c.cik, c.ticker, c.start).exists() or stop or new >= max_new:
            continue
        try:
            text = fetch(c.ticker, max(START, f"{c.start:%Y-%m-%d}"), f"{c.end:%Y-%m-%d}", token, deadline)
        except Limit as e:
            stop = str(e)
            continue
        new += 1
        if not text:  # nothing under this ticker; do not keep an empty file, so it is tried again
            continue
        _cache(c.cik, c.ticker, c.start).write_bytes(gzip.compress(text.encode()))
        if new % 25 == 0:
            print(f"  {new} listings fetched", flush=True)
        time.sleep(1)
    have = [c for c in order.itertuples() if _cache(c.cik, c.ticker, c.start).exists()]
    log += [f"- Fetched this run: {new}", f"- Listings with a price file: {len(have)}",
            f"- Still to fetch: {len(matched) - len(have)}"]
    if stop:
        log.append(f"- Stopped by the price service: {stop}")

    rows = []
    if market.exists():
        mkt = closes(gzip.decompress(market.read_bytes()).decode())
        cal, m = mkt.index, mkt.values
        for c in have:
            text = gzip.decompress(_cache(c.cik, c.ticker, c.start).read_bytes()).decode()
            s = on_calendar(closes(text), cal)
            listed_to = int(cal.searchsorted(c.end, side="right")) - 1
            # Each 10-K is measured on the listing that was trading the day it was filed.
            for f in fy[(fy.cik == c.cik) & (fy.day >= c.start) & (fy.day <= c.end)].itertuples():
                rows.append({"cik": c.cik, "accessionNumber": f.accessionNumber, "ticker": c.ticker,
                             **window_returns(s, m, cal, f.acceptance, listed_to)})
    out = pd.DataFrame(rows, columns=["cik", "accessionNumber", "ticker"] + [f"xret_{h}" for h in HORIZONS] + ["delisted_12m"] + PATH_COLS)
    out = out.drop_duplicates(["cik", "accessionNumber"])
    out.to_parquet(config.DERIVED / "returns.parquet", index=False)
    log += [f"- Companies with returns: {out.cik.nunique()}",
            f"- Annual reports with a 12-month return: {int(out.xret_12m.notna().sum())} of {len(fy)}",
            f"- Of those, stock stopped trading within the 12 months: {int(out.delisted_12m.fillna(False).sum())}",
            "", "## Companies with no ticker match", ""]
    log += [f"- {n}" for n in tmap[tmap.ticker.isna()].name]
    (config.DERIVED / "price_log.md").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log[:12]))


if __name__ == "__main__":
    main()
