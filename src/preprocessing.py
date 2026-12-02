# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 02:30:33 2026

@author: hp
"""

"""
Data Preprocessing & Wide Analytical Dataset Builder.
Transforms normalized Star Schema facts into clean quarterly and annual DataFrames
with validated financial statement routing (no cross-metric fallback).
"""
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
import streamlit as st

from src.data_loader import load_raw_statements, build_star_schema_sqlite, query_star_schema

# Canonical metric mapping: (output_column_name, statement_name, exact_line_item_names)
METRIC_SPEC: List[Tuple[str, str, List[str]]] = [
    ("Revenue", "Income Statement", ["Revenue"]),
    ("Cost_of_Revenue", "Income Statement", ["Cost of Revenue"]),
    ("Gross_Profit", "Income Statement", ["Gross Profit"]),
    ("Operating_Expenses", "Income Statement", ["Operating Expenses"]),
    ("Operating_Income", "Income Statement", ["Operating Income"]),
    ("EBITDA", "Income Statement", ["EBITDA"]),
    ("Pretax_Income", "Income Statement", ["Pretax Income"]),
    ("Income_Tax_Expense", "Income Statement", ["Income Tax Expense"]),
    ("Net_Income", "Income Statement", ["Net Income"]),
    ("Net_Income_to_Common", "Income Statement", ["Net Income to Common"]),
    ("EPS_Basic", "Income Statement", ["EPS (Basic)"]),
    ("EPS_Diluted", "Income Statement", ["EPS (Diluted)"]),
    ("Shares_Basic", "Income Statement", ["Shares Outstanding (Basic)"]),
    ("Operating_Cash_Flow", "Cash Flow", ["Operating Cash Flow"]),
    ("Capital_Expenditures", "Cash Flow", ["Capital Expenditures"]),
    ("Investing_Cash_Flow", "Cash Flow", ["Investing Cash Flow"]),
    ("Financing_Cash_Flow", "Cash Flow", ["Financing Cash Flow"]),
    ("Free_Cash_Flow", "Cash Flow", ["Free Cash Flow"]),
    ("Cash_and_Equivalents", "Balance Sheet", ["Cash & Equivalents"]),
    ("Cash_and_ST_Investments", "Balance Sheet", ["Cash & Short-Term Investments"]),
    ("Total_Current_Assets", "Balance Sheet", ["Total Current Assets"]),
    ("Total_Assets", "Balance Sheet", ["Total Assets"]),
    ("Total_Current_Liabilities", "Balance Sheet", ["Total Current Liabilities"]),
    ("Total_Liabilities", "Balance Sheet", ["Total Liabilities"]),
    ("Shareholders_Equity", "Balance Sheet", ["Shareholders' Equity"]),
    ("Total_Debt", "Balance Sheet", ["Total Debt"]),
    ("Working_Capital", "Balance Sheet", ["Working Capital"]),
]


def _norm(val: str) -> str:
    s = str(val).lower().replace("&", " and ")
    return "_".join("".join(ch if ch.isalnum() else " " for ch in s).split())


def build_quarterly_dataset(long_df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
    """
    Pivot validated financial statement items into a clean quarterly wide table
    indexed by (company, year, quarter_num, quarter, year_quarter, period_end_date).
    """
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
        cand_norms = [_norm(x) for x in candidate_items]

        sub = long_norm[
            (long_norm["_stmt_norm"] == stmt_target)
            & (long_norm["_item_norm"].isin(cand_norms))
        ].copy()

        if sub.empty:
            wide[col_name] = np.nan
            validation_notes.append(f"Missing metric '{col_name}' from '{stmt}'.")
            continue

        # Deduplicate if multiple aliases exist, preferring order in candidate_items
        sub["priority"] = sub["_item_norm"].apply(lambda x: cand_norms.index(x))
        sub = sub.sort_values("priority").drop_duplicates(subset=["company", "period_end_date"])

        wide = wide.merge(
            sub[["company", "period_end_date", "value"]].rename(columns={"value": col_name}),
            on=["company", "period_end_date"],
            how="left",
        )

    # Audit check: confirm Operating Cash Flow and Free Cash Flow are distinct series
    if "Operating_Cash_Flow" in wide.columns and "Free_Cash_Flow" in wide.columns:
        identical = np.allclose(
            wide["Operating_Cash_Flow"].fillna(0),
            wide["Free_Cash_Flow"].fillna(0),
        )
        if identical:
            validation_notes.append(
                "ALERT: Operating Cash Flow and Free Cash Flow values are identical across all periods. Check Cash Flow mapping."
            )

    # Derived profitability & financial ratios (quarterly)
    wide["Gross_Margin_Pct"] = np.where(wide["Revenue"] != 0, (wide["Gross_Profit"] / wide["Revenue"]) * 100, np.nan)
    wide["Operating_Margin_Pct"] = np.where(wide["Revenue"] != 0, (wide["Operating_Income"] / wide["Revenue"]) * 100, np.nan)
    wide["Net_Margin_Pct"] = np.where(wide["Revenue"] != 0, (wide["Net_Income"] / wide["Revenue"]) * 100, np.nan)
    wide["FCF_Margin_Pct"] = np.where(wide["Revenue"] != 0, (wide["Free_Cash_Flow"] / wide["Revenue"]) * 100, np.nan)
    wide["OCF_to_NI_Ratio"] = np.where(wide["Net_Income"] != 0, wide["Operating_Cash_Flow"] / wide["Net_Income"],
