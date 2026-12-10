# Early test results

10057 firm-years, 857 companies, fiscal 2012-2025.
203 signal-outcome pairs tested. 'FDR' marks pairs that survive a 10% false-discovery-rate correction.
Spread = worst-quintile minus best-quintile outcome, signed so positive means the warning sign worked.

## Outcome base rates

- Severe event within 12 months (bankruptcy, non-reliance, delisting notice, debt default, late filing): 0.064
- Material impairment 8-K within 12 months: 0.025
- Restructuring 8-K within 12 months: 0.050
- 10-K amended within 12 months: 0.065
- Next-year revenue growth: 0.090
- Next-year change in return on assets: -0.001
- Net loss next year: 0.129

## Strongest results

| signal | outcome | spread | 95% CI | p | FDR | n |
|---|---|---|---|---|---|---|
| item7_new_sentence_share | ev_severe | +0.045 | [+0.017, +0.070] | 0.000 | yes | 3266 |
| item3_new_sentence_share | ev_severe | +0.027 | [+0.009, +0.045] | 0.000 | yes | 3213 |
| item7_new_sentence_share | fwd_loss | +0.096 | [+0.055, +0.142] | 0.000 | yes | 2596 |
| item1a_sim_cosine | ev_severe | +0.060 | [+0.028, +0.089] | 0.000 | yes | 3175 |
| rf_added_share | ev_severe | +0.096 | [+0.067, +0.128] | 0.000 | yes | 3161 |
| kpi_dropped | fwd_roa_change | -0.007 | [-0.011, -0.003] | 0.000 | yes | 7972 |
| rf_turned_realized | fwd_rev_growth | -0.039 | [-0.064, -0.015] | 0.000 | yes | 2426 |
| rf_added_share | fwd_loss | +0.083 | [+0.047, +0.116] | 0.000 | yes | 2527 |
| kpi_dropped | fwd_rev_growth | -0.028 | [-0.042, -0.016] | 0.000 | yes | 7470 |
| kpi_dropped | ev_10k_amend | -0.023 | [-0.038, -0.010] | 0.000 | yes | 9198 |
| tone_change | fwd_rev_growth | +0.015 | [+0.005, +0.025] | 0.000 | yes | 7470 |
| tone_change | ev_10k_amend | +0.026 | [+0.012, +0.039] | 0.000 | yes | 9198 |
| item7_lm_uncertainty | ev_10k_amend | -0.030 | [-0.043, -0.018] | 0.000 | yes | 10057 |
| item7_lm_negative | ev_10k_amend | -0.029 | [-0.043, -0.017] | 0.000 | yes | 10057 |
| spec_change | ev_10k_amend | +0.027 | [+0.014, +0.040] | 0.000 | yes | 9198 |
| spec_change | fwd_rev_growth | +0.014 | [+0.003, +0.023] | 0.000 | yes | 7470 |
| say_do_gap | fwd_rev_growth | -0.077 | [-0.106, -0.053] | 0.000 | yes | 5652 |
| item7_hedge_rate | ev_10k_amend | -0.030 | [-0.043, -0.017] | 0.000 | yes | 10057 |
| lag_vs_own_median | fwd_loss | +0.059 | [+0.030, +0.095] | 0.000 | yes | 8049 |
| dso_change | fwd_roa_change | -0.016 | [-0.024, -0.010] | 0.000 | yes | 5616 |
| dso_change | fwd_rev_growth | -0.207 | [-0.367, -0.112] | 0.000 | yes | 5722 |
| lag_vs_own_median | ev_severe | +0.037 | [+0.020, +0.055] | 0.000 | yes | 9200 |
| inventory_growth_minus_sales | fwd_rev_growth | -0.080 | [-0.113, -0.049] | 0.000 | yes | 4556 |
| accruals_to_assets | ev_severe | -0.052 | [-0.073, -0.033] | 0.000 | yes | 9654 |
| allowance_ratio_change | fwd_loss | -0.068 | [-0.106, -0.028] | 0.000 | yes | 4066 |
| allowance_ratio_change | fwd_rev_growth | -0.070 | [-0.105, -0.045] | 0.000 | yes | 3906 |
| accruals_to_assets | fwd_roa_change | +0.050 | [+0.042, +0.059] | 0.000 | yes | 8754 |
| accruals_to_assets | fwd_loss | -0.188 | [-0.219, -0.155] | 0.000 | yes | 8754 |
| accruals_to_assets | ev_2_05 | -0.031 | [-0.047, -0.013] | 0.000 | yes | 9654 |
| accruals_to_assets | ev_10k_amend | -0.035 | [-0.055, -0.016] | 0.000 | yes | 9654 |

## Risk-factor foreshadowing

| topic added | 8-K item | firm-years | rate if added | rate otherwise | lift | p (one-sided) |
|---|---|---|---|---|---|---|
| internal_control | 4.02 | 76 | 0.026 | 0.003 | 8.17 | 0.031 |
| listing | 3.01 | 15 | 0.267 | 0.039 | 6.84 | 0.002 |
| debt_covenants | 1.03 | 158 | 0.025 | 0.004 | 6.60 | 0.006 |
| internal_control | 4.01 | 84 | 0.060 | 0.010 | 5.79 | 0.002 |
| debt_covenants | 2.04 | 154 | 0.039 | 0.011 | 3.43 | 0.011 |
| going_concern_liquidity | 1.03 | 307 | 0.010 | 0.004 | 2.28 | 0.173 |
| going_concern_liquidity | 2.04 | 303 | 0.017 | 0.012 | 1.36 | 0.326 |
| impairment | 2.06 | 110 | 0.018 | 0.018 | 1.03 | 0.587 |
| key_personnel | 5.02 | 11 | 0.727 | 0.725 | 1.00 | 0.644 |
| cybersecurity | 1.05 | 200 | 0.000 | 0.003 | nan | 1.000 |
| restructuring | 2.05 | 39 | 0.000 | 0.036 | nan | 1.000 |

## Signal coverage (share of firm-years with a value)

- item1a_new_sentence_share: 0.32
- item7_new_sentence_share: 0.32
- item3_new_sentence_share: 0.32
- item1a_sim_cosine: 0.32
- rf_added_share: 0.31
- rf_turned_realized: 0.31
- rf_realized_delta_matched: 0.31
- kpi_dropped: 0.91
- kpi_dropped_curated: 0.91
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
