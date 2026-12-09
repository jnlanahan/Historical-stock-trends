"""Overlooked balance-sheet shifts, computed from XBRL 'company facts' exactly
as each 10-K reported them (values tied to that filing's accession number, so
later restatements do not leak backwards)."""
from __future__ import annotations

import math

import pandas as pd

from . import sec

TAGS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet"],
    "cogs": ["CostOfGoodsAndServicesSold", "CostOfRevenue", "CostOfGoodsSold", "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "pretax": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "current_tax": ["CurrentIncomeTaxExpenseBenefit"],
    "current_fed_tax": ["CurrentFederalTaxExpenseBenefit"],
    "current_state_tax": ["CurrentStateAndLocalTaxExpenseBenefit"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "assets": ["Assets"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "receivables": ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"],
    "allowance": ["AllowanceForDoubtfulAccountsReceivableCurrent", "AccountsReceivableAllowanceForCreditLossCurrent"],
    "inventory": ["InventoryNet"],
    "inv_finished": ["InventoryFinishedGoods", "InventoryFinishedGoodsNetOfReserves"],
    "inv_raw": ["InventoryRawMaterials", "InventoryRawMaterialsNetOfReserves", "InventoryRawMaterialsAndSupplies"],
    "inv_wip": ["InventoryWorkInProcess", "InventoryWorkInProcessNetOfReserves"],
    "payables": ["AccountsPayableCurrent"],
    "deferred_revenue": ["ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"],
    "rpo": ["RevenueRemainingPerformanceObligation"],
    "goodwill": ["Goodwill"],
    "warranty": ["ProductWarrantyAccrual", "ProductWarrantyAccrualCurrent"],
    "warranty_prior_change": ["ProductWarrantyAccrualPreexistingIncreaseDecrease"],
    "supplier_finance": ["SupplierFinanceProgramObligation", "SupplierFinanceProgramObligationCurrent"],
    "prepaid": ["PrepaidExpenseCurrent"],
    "other_current_assets": ["OtherAssetsCurrent"],
    "pension_funded": ["DefinedBenefitPlanFundedStatusOfPlan"],
    "valuation_allowance": ["DeferredTaxAssetsValuationAllowance"],
}
FLOWS = {"revenue", "cogs", "net_income", "pretax", "current_tax", "current_fed_tax", "current_state_tax",
         "cfo", "warranty_prior_change"}


def _pick(facts: dict, tags: list[str], accn: str, end: pd.Timestamp, flow: bool):
    """First tag with a value reported in this filing for this period."""
    ug = facts.get("facts", {}).get("us-gaap", {})
    for t in tags:
        units = ug.get(t, {}).get("units", {})
        for unit, vals in units.items():
            if unit != "USD":
                continue
            best = None
            for v in vals:
                if v.get("accn") != accn:
                    continue
                try:
                    e = pd.Timestamp(v["end"])
                except Exception:
                    continue
                if abs((e - end).days) > 10:
                    continue
                if flow:
                    if "start" not in v:
                        continue
                    dur = (e - pd.Timestamp(v["start"])).days
                    if not 340 <= dur <= 380:
                        continue
                elif "start" in v:
                    continue
                best = v["val"]
            if best is not None:
                return float(best)
    return None


def raw_values(cik: int, annual: pd.DataFrame) -> pd.DataFrame:
    try:
        facts = sec.companyfacts(cik)
    except sec.SecError:
        return pd.DataFrame()
    rows = []
    for _, r in annual.iterrows():
        accn, end = r["accessionNumber"], r["reportDate"]
        row = {"cik": cik, "accessionNumber": accn, "fiscal_year": r["fiscal_year"]}
        for k, tags in TAGS.items():
            row[k] = _pick(facts, tags, accn, end, k in FLOWS)
        # Prior-year values as reported in this same filing (comparative columns).
        prev_end = end - pd.DateOffset(years=1)
        for k in ("revenue", "cogs", "receivables", "inventory", "inv_finished", "inv_raw", "inv_wip",
                  "payables", "deferred_revenue", "warranty", "current_tax", "pretax", "allowance",
                  "supplier_finance", "net_income", "assets"):
            row[k + "_py"] = _pick(facts, TAGS[k], accn, prev_end, k in FLOWS)
        rows.append(row)
    return pd.DataFrame(rows)


def _nz(a):
    return 0.0 if a is None or (isinstance(a, float) and math.isnan(a)) else a


def _g(a, b):
    if a is None or b is None or (isinstance(a, float) and math.isnan(a)) or (isinstance(b, float) and math.isnan(b)) or b == 0:
        return float("nan")
    return a / b - 1


def _r(a, b):
    if a is None or b is None or (isinstance(a, float) and math.isnan(a)) or (isinstance(b, float) and math.isnan(b)) or b == 0:
        return float("nan")
    return a / b


def ratios(v: pd.DataFrame) -> pd.DataFrame:
    if v.empty:
        return v
    out = v[["cik", "accessionNumber", "fiscal_year"]].copy()
    rows = []
    for _, x in v.iterrows():
        rev_g = _g(x.revenue, x.revenue_py)
        cogs = x.cogs
        if x.current_tax is None and x.current_fed_tax is not None:
            x = x.copy()
            x["current_tax"] = _nz(x.current_fed_tax) + _nz(x.current_state_tax)
        d = {
            "rev_growth": rev_g,
            # Days sales outstanding and its change
            "dso": 365 * _r(x.receivables, x.revenue),
            "dso_change": 365 * (_r(x.receivables, x.revenue) - _r(x.receivables_py, x.revenue_py)),
            # Inventory: finished goods piling up faster than sales (Bernard & Noel 1991)
            "fg_growth_minus_sales": _g(x.inv_finished, x.inv_finished_py) - rev_g,
            "raw_growth_minus_sales": _g(x.inv_raw, x.inv_raw_py) - rev_g,
            "fg_share": _r(x.inv_finished, _nz(x.inv_finished) + _nz(x.inv_raw) + _nz(x.inv_wip)),
            "inventory_growth_minus_sales": _g(x.inventory, x.inventory_py) - rev_g,
            # Payables stretch
            "dpo_change": 365 * (_r(x.payables, cogs) - _r(x.payables_py, x.cogs_py)),
            # Deferred revenue slowing versus revenue (Prakash & Sinha 2013)
            "defrev_growth_minus_sales": _g(x.deferred_revenue, x.deferred_revenue_py) - rev_g,
            # Allowance shrinking relative to receivables
            "allowance_ratio_change": _r(x.allowance, x.receivables) - _r(x.allowance_py, x.receivables_py),
            # Warranty reserve versus sales, and releases of old warranty estimates
            "warranty_to_sales_change": _r(x.warranty, x.revenue) - _r(x.warranty_py, x.revenue_py),
            "warranty_release": int(_nz(x.warranty_prior_change) < 0),
            # Taxable versus book income (Lev & Nissim 2004)
            "tax_to_book_change": _r(x.current_tax, x.pretax) - _r(x.current_tax_py, x.pretax_py),
            "goodwill_to_equity": _r(x.goodwill, x.equity),
            "accruals_to_assets": _r(x.net_income - x.cfo, x.assets) if (x.net_income is not None and x.cfo is not None) else float("nan"),
            "soft_assets_share": _r(_nz(x.prepaid) + _nz(x.other_current_assets), x.assets) if (x.prepaid is not None or x.other_current_assets is not None) else float("nan"),
            "pension_funded_to_assets": _r(x.pension_funded, x.assets),
            "supplier_finance_to_payables": _r(x.supplier_finance, x.payables),
            "roa": _r(x.net_income, x.assets),
        }
        rows.append(d)
    return pd.concat([out.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def forward_fundamentals(r: pd.DataFrame) -> pd.DataFrame:
    """Next year's revenue growth and ROA change, used as outcomes."""
    r = r.sort_values(["cik", "fiscal_year"]).copy()
    nxt = r.groupby("cik").shift(-1)
    same = (nxt["fiscal_year"] == r["fiscal_year"] + 1)
    r["fwd_rev_growth"] = nxt["rev_growth"].where(same)
    r["fwd_roa_change"] = (nxt["roa"] - r["roa"]).where(same)
    r["fwd_loss"] = (nxt["roa"] < 0).astype(float).where(same & nxt["roa"].notna())
    return r[["cik", "accessionNumber", "fwd_rev_growth", "fwd_roa_change", "fwd_loss"]]
