import pandas as pd

from hst import early_tests


def test_open_event_windows_are_blanked():
    df = pd.DataFrame({"acceptance": ["2024-01-15 12:00:00+00:00", "2026-03-01 12:00:00+00:00"],
                       "ev_2_06": [0, 0], "prior_ev_2_06": [1, 1]})
    out = early_tests.mask_open_windows(df, pd.Timestamp("2026-12-09", tz="UTC"))
    assert out["ev_2_06"].iloc[0] == 0
    assert pd.isna(out["ev_2_06"].iloc[1])
    assert out["prior_ev_2_06"].tolist() == [1, 1]
