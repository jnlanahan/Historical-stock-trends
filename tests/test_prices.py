import numpy as np
import pandas as pd

from hst import prices

CAL = pd.bdate_range("2020-01-01", periods=400)
MKT = np.full(400, 100.0)  # flat market, so excess return equals the stock's return


def _run(px, accepted, listed_to=399):
    return prices.window_returns(prices.on_calendar(px, CAL), MKT, CAL, pd.Timestamp(accepted, tz="UTC"), listed_to)


def test_return_starts_at_the_first_close_after_the_report_is_public():
    px = pd.Series(np.arange(400.0) + 100, index=CAL)
    day = CAL[10]
    before_close = _run(px, f"{day:%Y-%m-%d} 15:00")   # 10am New York: that day's close
    after_close = _run(px, f"{day:%Y-%m-%d} 22:00")    # 5pm New York: next day's close
    assert np.isclose(before_close["xret_3m"], (110 + 63) / 110 - 1)
    assert np.isclose(after_close["xret_3m"], (111 + 63) / 111 - 1)
    assert np.isclose(before_close["xret_1w"], (109 + 5) / 109 - 1)


def test_stock_that_stops_trading_keeps_its_last_price():
    px = pd.Series(100.0, index=CAL[:101])
    px.iloc[100] = 10.0                                  # collapses, then delists
    r = _run(px, f"{CAL[10]:%Y-%m-%d} 15:00", listed_to=100)
    assert np.isclose(r["xret_12m"], -0.9) and r["delisted_12m"]
    assert np.isclose(r["xret_3m"], 0.0)


def test_missing_prices_for_a_listed_stock_are_unknown_not_a_delisting():
    px = pd.Series(100.0, index=CAL[:101])
    r = _run(px, f"{CAL[10]:%Y-%m-%d} 15:00", listed_to=399)
    assert np.isnan(r["xret_12m"]) and not r["delisted_12m"]


def test_window_not_finished_yet_is_blank():
    px = pd.Series(100.0, index=CAL)
    assert np.isnan(_run(px, f"{CAL[300]:%Y-%m-%d} 15:00")["xret_12m"])


def test_reused_ticker_is_matched_by_date():
    listing = pd.DataFrame({"ticker": ["DO", "DO"],
                            "startDate": pd.to_datetime(["1995-10-11", "2022-03-30"]),
                            "endDate": pd.to_datetime(["2022-02-03", "2024-09-04"])})
    assert prices.pick(listing, "do", pd.Timestamp("2014-02-20")).endDate == pd.Timestamp("2022-02-03")
    assert prices.pick(listing, "DO", pd.Timestamp("2022-03-01")) is None


def test_company_relisted_after_bankruptcy_gets_both_listings(monkeypatch):
    listing = pd.DataFrame({"ticker": ["BTU", "BTU", "VAL"],
                            "startDate": pd.to_datetime(["2001-05-22", "2017-04-03", "1992-03-17"]),
                            "endDate": pd.to_datetime(["2017-03-31", "2026-12-09", "2017-07-14"])})
    days = pd.to_datetime(["2014-02-20", "2016-03-01", "2018-02-20"])
    fy = pd.DataFrame({"cik": 1, "accessionNumber": ["a", "b", "c"], "acceptance": days, "day": days})
    sample = pd.DataFrame({"cik": [1], "name": ["Coal Co"], "tickers": ["BTU"]})
    monkeypatch.setattr(prices, "filed_ticker", lambda cik, acc: "BTU")
    m = prices.ticker_map(sample, fy, listing)
    assert sorted(m.start.dt.year) == [2001, 2017]          # old shares and new shares, not Valspar's VAL


def test_price_path_runs_from_a_year_before_to_a_year_after():
    cal = pd.bdate_range("2018-01-01", periods=800)
    mkt = np.full(800, 100.0)
    px = pd.Series(np.r_[np.linspace(200, 100, 301), np.full(499, 100.0)], index=cal)   # halves, then flat
    s = prices.on_calendar(px, cal)
    path = prices.price_path(s, mkt, 300, 799)
    assert len(path) == 25 and path[0] == 0
    assert np.isclose(path[12], 100 / s[48] - 1) and np.isclose(path[24], path[12])
    assert prices.price_path(s, mkt, 100, 799) is None                                  # no full year before
