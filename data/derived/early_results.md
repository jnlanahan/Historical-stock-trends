# Early test results

10057 firm-years, 857 companies, fiscal 2012-2025.
319 signal-outcome pairs tested. 'FDR' marks pairs that survive a 10% false-discovery-rate correction.
Spread = worst-quintile minus best-quintile outcome, signed so positive means the warning sign worked.

## Outcome base rates

- Severe event within 12 months (bankruptcy, non-reliance, delisting notice, debt default, late filing): 0.065
- Material impairment 8-K within 12 months: 0.026
- Restructuring 8-K within 12 months: 0.051
- 10-K amended within 12 months: 0.067
- Next-year revenue growth: 0.090
- Next-year change in return on assets: -0.001
- Net loss next year: 0.129
- Stock return minus the market, week the report came out: 0.003
- Stock return minus the market, next 3 months: -0.012
- Stock return minus the market, next 6 months: -0.019
- Stock return minus the market, next 12 months: -0.005

## Strongest results

| signal | outcome | spread | 95% CI | p | FDR | n |
|---|---|---|---|---|---|---|
| item1a_new_sentence_share | ev_10k_amend | +0.051 | [+0.029, +0.073] | 0.000 | yes | 7161 |
| item1a_new_sentence_share | fwd_rev_growth | -0.044 | [-0.064, -0.026] | 0.000 | yes | 6211 |
| item1a_new_sentence_share | fwd_loss | +0.089 | [+0.047, +0.120] | 0.000 | yes | 6687 |
| item7_new_sentence_share | fwd_rev_growth | -0.036 | [-0.060, -0.014] | 0.000 | yes | 6501 |
| rf_turned_realized | fwd_loss | +0.054 | [+0.037, +0.073] | 0.000 | yes | 6652 |
| item7_new_sentence_share | fwd_loss | +0.144 | [+0.112, +0.176] | 0.000 | yes | 7003 |
| rf_realized_delta_matched | fwd_loss | +0.038 | [+0.020, +0.055] | 0.000 | yes | 6652 |
| kpi_dropped | ev_2_05 | +0.020 | [+0.011, +0.030] | 0.000 | yes | 7946 |
| allowance_ratio_change | fwd_loss | -0.068 | [-0.106, -0.028] | 0.000 | yes | 4066 |
| allowance_ratio_change | fwd_rev_growth | -0.070 | [-0.105, -0.045] | 0.000 | yes | 3906 |
| item7_lm_negative | fwd_loss | +0.083 | [+0.040, +0.122] | 0.000 | yes | 8858 |
| inventory_growth_minus_sales | fwd_rev_growth | -0.080 | [-0.113, -0.049] | 0.000 | yes | 4556 |
| item7_lm_negative | fwd_roa_change | -0.007 | [-0.012, -0.002] | 0.000 | yes | 8764 |
| item7_lm_negative | fwd_rev_growth | +0.095 | [+0.030, +0.221] | 0.000 | yes | 8192 |
| item7_lm_negative | ev_severe | +0.031 | [+0.014, +0.053] | 0.000 | yes | 9463 |
| kpi_dropped_curated | fwd_loss | +0.069 | [+0.032, +0.106] | 0.000 | yes | 7420 |
| defrev_growth_minus_sales | xret_3m | +0.045 | [+0.015, +0.075] | 0.000 | yes | 1698 |
| dpo_change | fwd_rev_growth | -0.087 | [-0.115, -0.059] | 0.000 | yes | 3801 |
| rf_added_share | fwd_loss | +0.118 | [+0.089, +0.148] | 0.000 | yes | 6652 |
| rf_added_share | fwd_rev_growth | -0.045 | [-0.065, -0.026] | 0.000 | yes | 6183 |
| tax_to_book_change | xret_6m | -0.035 | [-0.056, -0.014] | 0.000 | yes | 4162 |
| accruals_to_assets | ev_10k_amend | -0.035 | [-0.055, -0.017] | 0.000 | yes | 9074 |
| item1a_sim_cosine | ev_10k_amend | +0.053 | [+0.033, +0.076] | 0.000 | yes | 7162 |
| item1a_sim_cosine | fwd_loss | +0.049 | [+0.016, +0.080] | 0.000 | yes | 6688 |
| dso_change | fwd_rev_growth | -0.207 | [-0.367, -0.112] | 0.000 | yes | 5722 |
| dso_change | fwd_roa_change | -0.016 | [-0.024, -0.010] | 0.000 | yes | 5616 |
| item1a_sim_cosine | ev_severe | +0.048 | [+0.025, +0.069] | 0.000 | yes | 7162 |
| item3_new_sentence_share | xret_3m | -0.016 | [-0.025, -0.006] | 0.000 | yes | 4511 |
| lag_vs_own_median | ev_severe | +0.039 | [+0.021, +0.059] | 0.000 | yes | 8606 |
| lag_vs_own_median | fwd_loss | +0.059 | [+0.030, +0.095] | 0.000 | yes | 8049 |

## Risk-factor foreshadowing

| topic added | 8-K item | firm-years | rate if added | rate otherwise | lift | p (one-sided) |
|---|---|---|---|---|---|---|
| debt_covenants | 1.03 | 921 | 0.021 | 0.002 | 13.05 | 0.000 |
| going_concern_liquidity | 1.03 | 1026 | 0.018 | 0.002 | 10.10 | 0.000 |
| listing | 3.01 | 78 | 0.141 | 0.041 | 3.41 | 0.000 |
| debt_covenants | 2.04 | 900 | 0.033 | 0.012 | 2.88 | 0.000 |
| internal_control | 4.01 | 373 | 0.038 | 0.015 | 2.51 | 0.002 |
| internal_control | 4.02 | 358 | 0.011 | 0.005 | 2.21 | 0.121 |
| going_concern_liquidity | 2.04 | 1015 | 0.026 | 0.012 | 2.08 | 0.001 |
| impairment | 2.06 | 637 | 0.028 | 0.022 | 1.27 | 0.193 |
| key_personnel | 5.02 | 44 | 0.841 | 0.755 | 1.11 | 0.128 |
| customer_concentration | 1.02 | 43 | 0.116 | 0.143 | 0.81 | 0.758 |
| restructuring | 2.05 | 280 | 0.032 | 0.041 | 0.78 | 0.817 |
| cybersecurity | 1.05 | 1371 | 0.000 | 0.001 | nan | 1.000 |

## Signal coverage (share of firm-years with a value)

- item1a_new_sentence_share: 0.76
- item7_new_sentence_share: 0.80
- item3_new_sentence_share: 0.79
- item1a_sim_cosine: 0.76
- rf_added_share: 0.76
- rf_turned_realized: 0.76
- rf_realized_delta_matched: 0.76
- kpi_dropped: 0.85
- kpi_dropped_curated: 0.85
- spec_change: 0.91
- item7_lm_negative: 1.00
- item7_lm_uncertainty: 1.00
- item7_hedge_rate: 1.00
- tone_change: 0.91
- say_do_gap: 0.63
- lag_vs_own_median: 0.91
- filed_friday: 1.00
- dso_change: 0.63
- fg_growth_minus_sales: 0.32
- raw_growth_minus_sales: 0.26
- inventory_growth_minus_sales: 0.50
- defrev_growth_minus_sales: 0.29
- dpo_change: 0.42
- allowance_ratio_change: 0.45
- warranty_to_sales_change: 0.08
- tax_to_book_change: 0.71
- accruals_to_assets: 0.96
- goodwill_to_equity: 0.78
- max_customer_pct: 1.00
