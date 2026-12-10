import pandas as pd

from hst import config, corpus_hf, run


def test_corpus_text_is_looked_up_by_the_year_the_period_ends(monkeypatch):
    asked = []
    monkeypatch.setattr(config, "TEXT_SOURCE", "hf")
    monkeypatch.setattr(corpus_hf, "load", lambda cik, year: asked.append(year) or {})
    run.load_sections(1, {"reportDate": pd.Timestamp("2013-12-31"), "filingDate": pd.Timestamp("2014-02-20")})
    assert asked == [2013]
