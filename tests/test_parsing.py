from collections import Counter

from hst import kpi, risk_factors, tenk_text, text_features

HTML = """
<html><body>
<div><b>TABLE OF CONTENTS</b></div>
<p>Item 1A. Risk Factors ........ 12</p>
<p>Item 1B. Unresolved Staff Comments ........ 20</p>
<p>Item 7. Management's Discussion and Analysis ........ 25</p>
<p>Item 8. Financial Statements ........ 40</p>
<div><span style="font-weight:bold">Item 1. Business</span></div>
<p>We make widgets. Acme Retail Corp. accounted for 14% of our net sales in 2023.</p>
<div><span style="font-weight:bold">Item 1A. Risk Factors</span></div>
<div><span style="font-weight:bold">Risks Related to Our Business</span></div>
<div><span style="font-weight:700">A security breach could harm our business and reputation.</span></div>
<p>Our systems may be subject to attacks by hackers. If a breach occurs, we could lose customer data and
incur significant costs. In 2023, we experienced a ransomware attack that disrupted our operations for two weeks.
We have incurred costs to remediate the incident.</p>
<div><i>We depend on a small number of customers for a large share of revenue.</i></div>
<p>The loss of a major customer could materially reduce our sales and profits and could adversely affect
our results of operations and financial condition in future periods, which may cause our stock price to fall.</p>
<div><b>Our indebtedness could limit our flexibility.</b></div>
<p>Our credit agreement contains covenants that may restrict our operations. If we breach a covenant,
the lenders could accelerate the indebtedness and we may not have sufficient cash to repay it.</p>
<div><span style="font-weight:bold">Item 1B. Unresolved Staff Comments</span></div>
<p>None.</p>
<div><span style="font-weight:bold">Item 7. Management's Discussion and Analysis of Financial Condition</span></div>
<p>Net sales increased 5% to $1,200 million. Comparable store sales were 3.2% and backlog was $400 million.
Backlog grew on strong orders. Our backlog at year end was $410 million.</p>
<table><tr><td>Comparable store sales</td><td>3.2</td><td>%</td></tr><tr><td>Net sales</td><td>$</td><td>1,200</td></tr></table>
<div><span style="font-weight:bold">Item 8. Financial Statements and Supplementary Data</span></div>
<p>See below.</p>
</body></html>
"""


def test_sections_skip_table_of_contents():
    text = tenk_text.html_to_text(HTML)
    s = tenk_text.extract_sections(text)
    assert "ransomware" in s.item1a
    assert "Comparable store sales" in s.item7
    assert "Unresolved" not in s.item1a.splitlines()[-1]


def test_risk_factor_split_and_tense():
    s = tenk_text.extract_sections(tenk_text.html_to_text(HTML))
    rfs = risk_factors.split_risk_factors(s.item1a)
    assert len(rfs) == 3
    assert rfs[0]["category"].startswith("Risks Related")
    assert "cybersecurity" in risk_factors.topics_of(rfs[0]["caption"], rfs[0]["body"])
    tp = risk_factors.tense_profile(rfs[0]["body"])
    assert tp["n_realized"] == 2 and tp["n_hypothetical"] >= 1
    assert risk_factors.tense_profile(rfs[1]["body"])["n_realized"] == 0


def test_turned_realized_detected_year_over_year():
    cur = tenk_text.extract_sections(tenk_text.html_to_text(HTML)).item1a
    prev = cur.replace(
        "In 2023, we experienced a ransomware attack that disrupted our operations for two weeks.\n"
        "We have incurred costs to remediate the incident.", ""
    ).replace(" In 2023, we experienced a ransomware attack that disrupted our operations for two weeks. We have incurred costs to remediate the incident.", "")
    feats, rows = risk_factors.compare_years(prev, cur)
    assert feats["rf_turned_realized"] == 1
    assert feats["rf_added"] == 0


def test_customer_and_kpi():
    s = tenk_text.extract_sections(tenk_text.html_to_text(HTML))
    c = text_features.major_customers(s.item1)
    assert c and c[0]["pct"] == 14.0 and "Acme" in c[0]["customer"]
    m = kpi.metric_mentions(s.item7)
    assert m["*backlog"] == 3
    res = kpi.compare(m, Counter())
    assert res["kpi_dropped_curated"] >= 1 and "backlog" in res["kpi_dropped_curated_list"]


def test_change_measures_mask_numbers():
    a = "Revenue rose 5% to $100 million in 2023. We opened ten stores."
    b = "Revenue rose 7% to $120 million in 2024. We opened ten stores."
    ch = text_features.change_vs_prior(b, a)
    assert ch["new_sentence_share"] == 0.0
