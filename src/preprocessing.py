from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
import streamlit as st

from src.data_loader import load_raw_statements, build_star_schema_sqlite, query_star_schema

METRIC_SPEC: List[Tuple[str, str, List[str]]] = [
    ("Revenue", "Income Statement", ["Revenue", "Total Revenue", "Revenues", "Sales", "Net Revenue"]),
    ("Cost_of_Revenue", "Income Statement", ["Cost of Revenue", "Cost of Goods Sold", "COGS", "Direct Costs"]),
    ("Gross_Profit", "Income Statement", ["Gross Profit", "Gross Income"]),
    ("Operating_Expenses", "Income Statement", ["Operating Expenses", "Total Operating Expenses", "SG&A", "Selling General and Admin"]),
    ("Operating_Income", "Income Statement", ["Operating Income", "Operating Profit", "EBIT"]),
    ("EBITDA", "Income Statement", ["EBITDA"]),
    ("Pretax_Income", "Income Statement", ["Pretax Income", "EBT", "Income Before Taxes", "Profit Before Tax"]),
    ("Income_Tax_Expense", "Income Statement", ["Income Tax Expense", "Income Taxes", "Tax Provision"]),
    ("Net_Income", "Income Statement", ["Net Income", "Net Profit", "Profit for the Period"]),
    ("Net_Income_to_Common", "Income Statement", ["Net Income to Common", "Net Income Available to Common"]),
    ("EPS_Basic", "Income Statement", ["EPS (Basic)", "Basic EPS", "Earnings Per Share Basic"]),
    ("EPS_Diluted", "Income Statement", ["EPS (Diluted)", "Diluted EPS", "Earnings Per Share Diluted"]),
    ("Shares_Basic", "Income Statement", ["Shares Outstanding (Basic)", "Basic Weighted Average Shares", "Weighted Average Shares"]),
    ("Operating_Cash_Flow", "Cash Flow", ["Operating Cash Flow", "Cash from Operating Activities", "Net Cash Provided by Operating Activities", "Cash Flows from Operating Activities"]),
    ("Capital_Expenditures", "Cash Flow", ["Capital Expenditures", "CapEx", "Purchase of Property Plant and Equipment", "Additions to Property Plant and Equipment"]),
    ("Investing_Cash_Flow", "Cash Flow", ["Investing Cash Flow", "Cash from Investing Activities", "Net Cash Used in Investing Activities", "Cash Flows from Investing Activities"]),
    ("Financing_Cash_Flow", "Cash Flow", ["Financing Cash Flow", "Cash from Financing Activities", "Net Cash Provided by Financing Activities", "Cash Flows from Financing Activities"]),
    ("Free_Cash_Flow", "Cash Flow", ["Free Cash Flow", "FCF"]),
    ("Cash_and_Equivalents", "Balance Sheet", ["Cash & Equivalents", "Cash and Cash Equivalents", "Cash", "Cash and Equivalents"]),
    ("Cash_and_ST_Investments", "Balance Sheet", ["Cash & Short-Term Investments", "Cash and Short Term Investments", "Cash and Marketable Securities"]),
    ("Total_Current_Assets", "Balance Sheet", ["Total Current Assets", "Current Assets"]),
    ("Total_Assets", "Balance Sheet", ["Total Assets", "Assets"]),
    ("Total_Current_Liabilities", "Balance Sheet", ["Total Current Liabilities", "Current Liabilities"]),
    ("Total_Liabilities", "Balance Sheet", ["Total Liabilities", "Liabilities"]),
    ("Shareholders_Equity", "Balance Sheet", ["Shareholders' Equity", "Stockholders' Equity", "Total Equity", "Total Shareholders Equity", "Shareholders Equity"]),
    ("Total_Debt", "Balance Sheet", ["Total Debt", "Debt", "Short and Long Term Debt", "Total Borrowings"]),
    ("Working_Capital", "Balance Sheet", ["Working Capital", "Net Working Capital"]),
]


def _norm(val: str) -> str:
    s = str(val).lower().replace("&", " and ").replace("'", "")
    return "_".join("".join(ch if ch.isalnum() else " " for ch in s).split())


def _match_metric(sub_df: pd.DataFrame, candidates: List[str]) -> pd.DataFrame:
    if sub_df.empty:
        return pd.DataFrame()

    cand_norms = [_norm(c) for c in candidates]
    exact = sub_df[sub_df["_item_norm"].isin(cand_norms)].copy()
    if not exact.empty:
        exact["priority"] = exact["_item_norm"].apply(lambda x: cand_norms.index(x))
        return exact.sort_values("priority").drop_duplicates(subset=["company", "period_end_date"])

    # Fallback partial token match if exact alias wasn't found
    matched_rows = []
    for idx, c_norm in enumerate(cand_norms):
        tokens = [t for t in c_norm.split("_") if len(t) > 2]
        if not tokens:
            continue
        mask = sub_df["_item_norm"].apply(lambda item: all(tok in item.split("_") for tok in tokens))
        part = sub_df[mask].copy()
        if not part.empty:
            part["priority"] = idx
            matched_rows.append(part)

    if not matched_rows:
        return pd.DataFrame()

    combined = pd.concat(matched_rows, ignore_index=True)
    return combined.sort_values("priority").drop_duplicates(subset=["company", "period_end_date"])


def build_quarterly_dataset(long_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    validation_notes: List[str] = []

    if long_df.empty:
        return pd.DataFrame(), ["No financial statement records loaded."]

    base_keys = (
        long_df[["company", "company_name", "period_end_date", "period_dt", "year", "quarter_num", "quarter", "year_quarter", "is_year_end"]]
        .drop_duplicates()
        .sort_values(["company", "period_dt"])
        .reset_index(drop=True)
    )

    wide = base_keys.copy()

    long_norm = long_df.copy()
    long_norm["_stmt_norm"] = long_norm["statement"].apply(_norm)
    long_norm["_item_norm"] = long_norm["line_item"].apply(_norm)

    for col_name, stmt, candidate_items in METRIC_SPEC:
        stmt_target = _norm(stmt)
        stmt_sub = long_norm[long_norm["_stmt_norm"] == stmt_target]
        chosen = _match_metric(stmt_sub, candidate_items)

        if chosen.empty:
            wide[col_name] = np.nan
            validation_notes.append(f"Missing metric '{col_name}' from '{stmt}'.")
            continue

        wide = wide.merge(
            chosen[["company", "period_end_date", "value"]].rename(columns={"value": col_name}),
            on=["company", "period_end_date"],
            how="left",
        )

    if "Operating_Cash_Flow" in wide.columns and "Free_Cash_Flow" in wide.columns:
        identical = np.allclose(
            wide["Operating_Cash_Flow"].fillna(0),
            wide["Free_Cash_Flow"].fillna(0),
        )
        if identical:
            validation_notes.append(
                "ALERT: Operating Cash Flow and Free Cash Flow values are identical across all periods. Check Cash Flow mapping."
            )

    wide["Gross_Margin_Pct"] = np.where(wide["Revenue"] != 0, (wide["Gross_Profit"] / wide["Revenue"]) * 100, np.nan)
    wide["Operating_Margin_Pct"] = np.where(wide["Revenue"] != 0, (wide["Operating_Income"] / wide["Revenue"]) * 100, np.nan)
    wide["Net_Margin_Pct"] = np.where(wide["Revenue"] != 0, (wide["Net_Income"] / wide["Revenue"]) * 100, np.nan)
    wide["FCF_Margin_Pct"] = np.where(wide["Revenue"] != 0, (wide["Free_Cash_Flow"] / wide["Revenue"]) * 100, np.nan)
    wide["OCF_to_NI_Ratio"] = np.where(wide["Net_Income"] != 0, wide["Operating_Cash_Flow"] / wide["Net_Income"], np.nan)
    wide["Debt_to_Equity"] = np.where(wide["Shareholders_Equity"] != 0, wide["Total_Debt"] / wide["Shareholders_Equity"], np.nan)
    wide["Liabilities_to_Assets_Pct"] = np.where(wide["Total_Assets"] != 0, (wide["Total_Liabilities"] / wide["Total_Assets"]) * 100, np.nan)
    wide["Current_Ratio"] = np.where(wide["Total_Current_Liabilities"] != 0, wide["Total_Current_Assets"] / wide["Total_Current_Liabilities"], np.nan)
    wide["ROE_Quarterly_Pct"] = np.where(wide["Shareholders_Equity"] != 0, (wide["Net_Income"] / wide["Shareholders_Equity"]) * 100, np.nan)
    wide["ROA_Quarterly_Pct"] = np.where(wide["Total_Assets"] != 0, (wide["Net_Income"] / wide["Total_Assets"]) * 100, np.nan)

    wide = wide.sort_values(["company", "period_dt"]).reset_index(drop=True)
    for col in ["Revenue", "Net_Income", "EPS_Basic", "Operating_Cash_Flow", "Free_Cash_Flow", "Total_Assets"]:
        wide[f"{col}_QoQ_Pct"] = wide.groupby("company")[col].pct_change(periods=1) * 100
        wide[f"{col}_YoY_Pct"] = wide.groupby("company")[col].pct_change(periods=4) * 100

    return wide, validation_notes


def build_annual_dataset(quarterly_df: pd.DataFrame) -> pd.DataFrame:
    if quarterly_df.empty:
        return pd.DataFrame()

    df = quarterly_df.sort_values(["company", "year", "quarter_num"]).copy()

    flow_cols = [
        "Revenue",
        "Cost_of_Revenue",
        "Gross_Profit",
        "Operating_Expenses",
        "Operating_Income",
        "EBITDA",
        "Pretax_Income",
        "Income_Tax_Expense",
        "Net_Income",
        "Net_Income_to_Common",
        "Operating_Cash_Flow",
        "Capital_Expenditures",
        "Investing_Cash_Flow",
        "Financing_Cash_Flow",
        "Free_Cash_Flow",
    ]

    stock_cols = [
        "Cash_and_Equivalents",
        "Cash_and_ST_Investments",
        "Total_Current_Assets",
        "Total_Assets",
        "Total_Current_Liabilities",
        "Total_Liabilities",
        "Shareholders_Equity",
        "Total_Debt",
        "Working_Capital",
    ]

    agg_flows = df.groupby(["company", "company_name", "year"], as_index=False)[flow_cols].sum(min_count=1)
    q_counts = df.groupby(["company", "year"], as_index=False)["quarter_num"].count().rename(columns={"quarter_num": "quarters_reported"})

    agg_eps = df.groupby(["company", "year"], as_index=False).agg(
        EPS_Basic_Avg=("EPS_Basic", "mean"),
        EPS_Basic_Sum=("EPS_Basic", "sum"),
        EPS_Diluted_Avg=("EPS_Diluted", "mean"),
        EPS_Diluted_Sum=("EPS_Diluted", "sum"),
    )

    ye_df = df.sort_values("quarter_num").groupby(["company", "year"], as_index=False).last()[["company", "year"] + stock_cols]

    annual = agg_flows.merge(q_counts, on=["company", "year"], how="left")
    annual = annual.merge(agg_eps, on=["company", "year"], how="left")
    annual = annual.merge(ye_df, on=["company", "year"], how="left")

    annual["Gross_Margin_Pct"] = np.where(annual["Revenue"] != 0, (annual["Gross_Profit"] / annual["Revenue"]) * 100, np.nan)
    annual["Operating_Margin_Pct"] = np.where(annual["Revenue"] != 0, (annual["Operating_Income"] / annual["Revenue"]) * 100, np.nan)
    annual["Net_Margin_Pct"] = np.where(annual["Revenue"] != 0, (annual["Net_Income"] / annual["Revenue"]) * 100, np.nan)
    annual["FCF_Margin_Pct"] = np.where(annual["Revenue"] != 0, (annual["Free_Cash_Flow"] / annual["Revenue"]) * 100, np.nan)
    annual["OCF_to_NI_Ratio"] = np.where(annual["Net_Income"] != 0, annual["Operating_Cash_Flow"] / annual["Net_Income"], np.nan)
    annual["Liabilities_to_Assets_Pct"] = np.where(annual["Total_Assets"] != 0, (annual["Total_Liabilities"] / annual["Total_Assets"]) * 100, np.nan)
    annual["Debt_to_Equity"] = np.where(annual["Shareholders_Equity"] != 0, annual["Total_Debt"] / annual["Shareholders_Equity"], np.nan)
    annual["ROE_Annual_Pct"] = np.where(annual["Shareholders_Equity"] != 0, (annual["Net_Income"] / annual["Shareholders_Equity"]) * 100, np.nan)
    annual["ROA_Annual_Pct"] = np.where(annual["Total_Assets"] != 0, (annual["Net_Income"] / annual["Total_Assets"]) * 100, np.nan)

    annual = annual.sort_values(["company", "year"]).reset_index(drop=True)
    for col in ["Revenue", "Net_Income", "EPS_Basic_Avg", "EPS_Basic_Sum", "Operating_Cash_Flow", "Free_Cash_Flow", "Total_Assets", "Total_Liabilities"]:
        annual[f"{col}_YoY_Pct"] = annual.groupby("company")[col].pct_change(periods=1) * 100

    return annual


@st.cache_data(show_spinner=False)
def get_processed_data() -> Dict:
    raw_long, missing_files, loaded_map = load_raw_statements()
    if raw_long.empty:
        return {
            "long_df": pd.DataFrame(),
            "quarterly_df": pd.DataFrame(),
            "annual_df": pd.DataFrame(),
            "missing_files": missing_files,
            "loaded_map": loaded_map,
            "validation_notes": ["Critical: No source Excel files could be loaded."],
            "db_path": None,
        }

    db_path = build_star_schema_sqlite(raw_long)
    star_long = query_star_schema(db_path)
    quarterly_df, validation_notes = build_quarterly_dataset(star_long)
    annual_df = build_annual_dataset(quarterly_df)

    return {
        "long_df": star_long,
        "quarterly_df": quarterly_df,
        "annual_df": annual_df,
        "missing_files": missing_files,
        "loaded_map": loaded_map,
        "validation_notes": validation_notes,
        "db_path": str(db_path),
    }
