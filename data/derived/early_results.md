# Early test results

1063 firm-years, 150 companies, fiscal 2012-2019.
196 signal-outcome pairs tested. 'FDR' marks pairs that survive a 10% false-discovery-rate correction.
Spread = worst-quintile minus best-quintile outcome, signed so positive means the warning sign worked.

## Outcome base rates

- Severe event within 12 months (bankruptcy, non-reliance, delisting notice, debt default, late filing): 0.061
- Material impairment 8-K within 12 months: 0.041
- Restructuring 8-K within 12 months: 0.061
- 10-K amended within 12 months: 0.070
- Next-year revenue growth: 0.069
- Next-year change in return on assets: -0.001
- Net loss next year: 0.112

## Strongest results

| signal | outcome | spread | 95% CI | p | FDR | n |
|---|---|---|---|---|---|---|
| item1a_new_sentence_share | ev_2_06 | +0.059 | [+0.026, +0.097] | 0.000 | yes | 826 |
| item3_new_sentence_share | ev_2_05 | +0.070 | [+0.037, +0.111] | 0.000 | yes | 874 |
| kpi_dropped_curated | ev_2_06 | -0.043 | [-0.065, -0.025] | 0.000 | yes | 905 |
| item7_lm_negative | fwd_rev_growth | +0.079 | [+0.041, +0.124] | 0.000 | yes | 817 |
| tone_change | fwd_loss | +0.160 | [+0.080, +0.233] | 0.000 | yes | 747 |
| dso_change | fwd_rev_growth | -0.169 | [-0.241, -0.106] | 0.000 | yes | 593 |
| accruals_to_assets | fwd_roa_change | +0.035 | [+0.023, +0.048] | 0.000 | yes | 877 |
| accruals_to_assets | fwd_loss | -0.204 | [-0.284, -0.126] | 0.000 | yes | 877 |
| allowance_ratio_change | fwd_rev_growth | -0.086 | [-0.155, -0.038] | 0.000 | yes | 411 |
| dpo_change | fwd_rev_growth | -0.093 | [-0.164, -0.023] | 0.005 | yes | 390 |
| rf_turned_realized | fwd_loss | +0.080 | [+0.024, +0.145] | 0.005 | yes | 679 |
| item1a_sim_cosine | fwd_roa_change | +0.011 | [+0.002, +0.021] | 0.010 |  | 671 |
| tone_change | fwd_roa_change | +0.013 | [+0.003, +0.024] | 0.010 |  | 737 |
| kpi_dropped | ev_severe | +0.039 | [+0.009, +0.069] | 0.010 |  | 905 |
| item3_new_sentence_share | ev_2_06 | +0.033 | [+0.007, +0.064] | 0.010 |  | 874 |
| item1a_sim_cosine | ev_2_05 | +0.063 | [+0.015, +0.123] | 0.015 |  | 827 |
| accruals_to_assets | ev_2_05 | -0.077 | [-0.146, -0.007] | 0.020 |  | 1001 |
| rf_added_share | fwd_roa_change | +0.012 | [+0.001, +0.022] | 0.025 |  | 670 |
| fg_growth_minus_sales | fwd_rev_growth | -0.041 | [-0.085, -0.006] | 0.025 |  | 291 |
| item7_new_sentence_share | fwd_roa_change | +0.010 | [+0.001, +0.019] | 0.025 |  | 714 |
| item7_hedge_rate | fwd_rev_growth | +0.061 | [+0.007, +0.112] | 0.025 |  | 817 |
| max_customer_pct | fwd_roa_change | +0.006 | [+0.001, +0.015] | 0.030 |  | 878 |
| rf_turned_realized | ev_2_05 | +0.037 | [+0.004, +0.075] | 0.030 |  | 825 |
| item7_new_sentence_share | ev_2_05 | +0.073 | [+0.008, +0.148] | 0.030 |  | 878 |
| say_do_gap | ev_severe | -0.066 | [-0.135, -0.008] | 0.035 |  | 636 |
| item1a_sim_cosine | fwd_rev_growth | -0.042 | [-0.083, -0.003] | 0.035 |  | 620 |
| item1a_new_sentence_share | fwd_roa_change | +0.010 | [+0.001, +0.021] | 0.035 |  | 671 |
| rf_realized_delta_matched | ev_2_05 | +0.041 | [+0.003, +0.083] | 0.040 |  | 825 |
| inventory_growth_minus_sales | fwd_roa_change | +0.016 | [+0.000, +0.029] | 0.045 |  | 422 |
| accruals_to_assets | ev_2_06 | -0.041 | [-0.087, -0.003] | 0.045 |  | 1001 |

## Risk-factor foreshadowing

| topic added | 8-K item | firm-years | rate if added | rate otherwise | lift | p (one-sided) |
|---|---|---|---|---|---|---|
| listing | 3.01 | 14 | 0.214 | 0.026 | 8.25 | 0.006 |
| internal_control | 4.02 | 56 | 0.054 | 0.008 | 7.04 | 0.016 |
| going_concern_liquidity | 1.03 | 130 | 0.015 | 0.004 | 4.34 | 0.134 |
| restructuring | 2.05 | 50 | 0.200 | 0.056 | 3.56 | 0.001 |
| internal_control | 4.01 | 56 | 0.054 | 0.015 | 3.52 | 0.069 |
| going_concern_liquidity | 2.04 | 130 | 0.054 | 0.020 | 2.68 | 0.031 |
| debt_covenants | 2.04 | 123 | 0.049 | 0.021 | 2.31 | 0.070 |
| debt_covenants | 1.03 | 123 | 0.008 | 0.005 | 1.73 | 0.491 |
| impairment | 2.06 | 96 | 0.062 | 0.039 | 1.62 | 0.192 |
| key_personnel | 5.02 | 77 | 0.935 | 0.900 | 1.04 | 0.217 |
| customer_concentration | 1.02 | 10 | 0.100 | 0.157 | 0.64 | 0.820 |
| cybersecurity | 1.05 | 207 | 0.000 | 0.000 | nan | 1.000 |

## Signal coverage (share of firm-years with a value)

- item1a_new_sentence_share: 0.78
- item7_new_sentence_share: 0.83
- item3_new_sentence_share: 0.82
- item1a_sim_cosine: 0.78
- rf_added_share: 0.78
- rf_turned_realized: 0.78
- rf_realized_delta_matched: 0.78
- kpi_dropped: 0.85
- kpi_dropped_curated: 0.85
- spec_change: 0.85
- item7_lm_negative: 1.00
- item7_lm_uncertainty: 1.00
- item7_hedge_rate: 1.00
- tone_change: 0.85
- say_do_gap: 0.60
- lag_vs_own_median: 0.86
- filed_friday: 1.00
- dso_change: 0.64
- fg_growth_minus_sales: 0.31
- raw_growth_minus_sales: 0.25
- inventory_growth_minus_sales: 0.49
- defrev_growth_minus_sales: 0.22
- dpo_change: 0.43
- allowance_ratio_change: 0.48
- warranty_to_sales_change: 0.09
- tax_to_book_change: 0.72
- accruals_to_assets: 0.94
- goodwill_to_equity: 0.82
- max_customer_pct: 1.00
