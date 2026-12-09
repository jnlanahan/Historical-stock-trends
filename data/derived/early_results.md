# Early test results

5990 firm-years, 857 companies, fiscal 2012-2019.
203 signal-outcome pairs tested. 'FDR' marks pairs that survive a 10% false-discovery-rate correction.
Spread = worst-quintile minus best-quintile outcome, signed so positive means the warning sign worked.

## Outcome base rates

- Severe event within 12 months (bankruptcy, non-reliance, delisting notice, debt default, late filing): 0.047
- Material impairment 8-K within 12 months: 0.029
- Restructuring 8-K within 12 months: 0.056
- 10-K amended within 12 months: 0.073
- Next-year revenue growth: 0.096
- Next-year change in return on assets: -0.001
- Net loss next year: 0.119

## Strongest results

| signal | outcome | spread | 95% CI | p | FDR | n |
|---|---|---|---|---|---|---|
| item1a_new_sentence_share | ev_severe | +0.053 | [+0.031, +0.076] | 0.000 | yes | 4717 |
| item1a_new_sentence_share | ev_2_06 | +0.026 | [+0.012, +0.041] | 0.000 | yes | 4717 |
| item1a_new_sentence_share | ev_10k_amend | +0.051 | [+0.022, +0.083] | 0.000 | yes | 4717 |
| item1a_new_sentence_share | fwd_rev_growth | -0.044 | [-0.067, -0.021] | 0.000 | yes | 3571 |
| item1a_new_sentence_share | fwd_loss | +0.117 | [+0.081, +0.151] | 0.000 | yes | 3943 |
| item1a_new_sentence_share | fwd_roa_change | +0.015 | [+0.006, +0.028] | 0.000 | yes | 3896 |
| item7_new_sentence_share | ev_severe | +0.045 | [+0.026, +0.066] | 0.000 | yes | 4939 |
| item7_new_sentence_share | ev_2_06 | +0.029 | [+0.016, +0.043] | 0.000 | yes | 4939 |
| item7_new_sentence_share | fwd_loss | +0.153 | [+0.114, +0.191] | 0.000 | yes | 4127 |
| item7_new_sentence_share | ev_2_05 | +0.045 | [+0.024, +0.067] | 0.000 | yes | 4939 |
| item7_new_sentence_share | ev_10k_amend | +0.063 | [+0.036, +0.093] | 0.000 | yes | 4939 |
| item7_new_sentence_share | fwd_rev_growth | -0.044 | [-0.078, -0.017] | 0.000 | yes | 3735 |
| item1a_sim_cosine | fwd_loss | +0.076 | [+0.039, +0.111] | 0.000 | yes | 3943 |
| item1a_sim_cosine | ev_severe | +0.049 | [+0.025, +0.070] | 0.000 | yes | 4718 |
| item1a_sim_cosine | ev_2_05 | +0.045 | [+0.022, +0.066] | 0.000 | yes | 4718 |
| item1a_sim_cosine | ev_2_06 | +0.026 | [+0.012, +0.040] | 0.000 | yes | 4718 |
| rf_added_share | ev_severe | +0.059 | [+0.036, +0.080] | 0.000 | yes | 4697 |
| rf_added_share | ev_10k_amend | +0.040 | [+0.015, +0.064] | 0.000 | yes | 4697 |
| item1a_sim_cosine | fwd_roa_change | +0.016 | [+0.009, +0.023] | 0.000 | yes | 3896 |
| rf_realized_delta_matched | fwd_loss | +0.060 | [+0.037, +0.081] | 0.000 | yes | 3925 |
| rf_turned_realized | fwd_loss | +0.081 | [+0.057, +0.105] | 0.000 | yes | 3925 |
| rf_added_share | fwd_loss | +0.112 | [+0.077, +0.152] | 0.000 | yes | 3925 |
| rf_added_share | fwd_roa_change | +0.017 | [+0.010, +0.026] | 0.000 | yes | 3878 |
| rf_added_share | fwd_rev_growth | -0.042 | [-0.065, -0.017] | 0.000 | yes | 3557 |
| tone_change | fwd_roa_change | +0.034 | [+0.022, +0.046] | 0.000 | yes | 4217 |
| tone_change | fwd_loss | +0.076 | [+0.043, +0.108] | 0.000 | yes | 4267 |
| say_do_gap | fwd_rev_growth | -0.073 | [-0.110, -0.044] | 0.000 | yes | 2900 |
| tone_change | fwd_rev_growth | +0.056 | [+0.027, +0.088] | 0.000 | yes | 3849 |
| item7_lm_negative | ev_2_05 | +0.056 | [+0.034, +0.082] | 0.000 | yes | 5990 |
| item7_lm_negative | fwd_rev_growth | +0.108 | [+0.075, +0.150] | 0.000 | yes | 4606 |

## Risk-factor foreshadowing

| topic added | 8-K item | firm-years | rate if added | rate otherwise | lift | p (one-sided) |
|---|---|---|---|---|---|---|
| internal_control | 4.02 | 303 | 0.056 | 0.003 | 18.28 | 0.000 |
| going_concern_liquidity | 1.03 | 804 | 0.020 | 0.001 | 13.47 | 0.000 |
| debt_covenants | 1.03 | 756 | 0.019 | 0.002 | 9.85 | 0.000 |
| listing | 3.01 | 79 | 0.177 | 0.021 | 8.33 | 0.000 |
| restructuring | 2.05 | 252 | 0.155 | 0.040 | 3.90 | 0.000 |
| debt_covenants | 2.04 | 745 | 0.036 | 0.011 | 3.18 | 0.000 |
| going_concern_liquidity | 2.04 | 799 | 0.033 | 0.012 | 2.77 | 0.000 |
| internal_control | 4.01 | 301 | 0.040 | 0.016 | 2.45 | 0.006 |
| impairment | 2.06 | 544 | 0.048 | 0.023 | 2.11 | 0.001 |
| customer_concentration | 1.02 | 33 | 0.182 | 0.135 | 1.35 | 0.283 |
| key_personnel | 5.02 | 44 | 0.841 | 0.758 | 1.11 | 0.142 |
| cybersecurity | 1.05 | 1147 | 0.000 | 0.000 | nan | 1.000 |

## Signal coverage (share of firm-years with a value)

- item1a_new_sentence_share: 0.79
- item7_new_sentence_share: 0.82
- item3_new_sentence_share: 0.81
- item1a_sim_cosine: 0.79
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
- say_do_gap: 0.57
- lag_vs_own_median: 0.86
- filed_friday: 1.00
- dso_change: 0.62
- fg_growth_minus_sales: 0.31
- raw_growth_minus_sales: 0.25
- inventory_growth_minus_sales: 0.49
- defrev_growth_minus_sales: 0.24
- dpo_change: 0.41
- allowance_ratio_change: 0.47
- warranty_to_sales_change: 0.08
- tax_to_book_change: 0.70
- accruals_to_assets: 0.95
- goodwill_to_equity: 0.78
- max_customer_pct: 1.00
