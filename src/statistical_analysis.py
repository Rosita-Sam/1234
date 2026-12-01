# -*- coding: utf-8 -*-
"""
Created on Tue Nov 24 02:36:47 2026

@author: hp
"""

"""
Statistical Analysis Module:
  - Descriptive Statistics: Mean, Sample Standard Deviation (ddof=1), Coefficient of Variation (CV%)
  - Pearson Correlation Matrix across core financial metrics
  - Ordinary Least Squares (OLS) Regression: Revenue vs. Net Income
"""
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

DEFAULT_STAT_METRICS = {
    "Revenue": "Revenue (EGP M)",
    "Gross_Profit": "Gross Profit (EGP M)",
    "Operating_Income": "Operating Income (EGP M)",
    "Net_Income": "Net Income (EGP M)",
    "EPS_Basic": "EPS Basic (EGP)",
    "Operating_Cash_Flow": "Operating Cash Flow (EGP M)",
    "Free_Cash_Flow": "Free Cash Flow (EGP M)",
    "Total_Assets": "Total Assets (EGP M)",
    "Total_Liabilities": "Total Liabilities (EGP M)",
    "Shareholders_Equity": "Shareholders' Equity (EGP M)",
}


def compute_descriptive_stats(
    quarterly_df: pd.DataFrame,
    company: str,
    metrics: List[str] = None,
) -> pd.DataFrame:
    """Compute N, Mean, Sample STD (ddof=1), Min, Median, Max, and CV% per metric."""
    if metrics is None:
        metrics = list(DEFAULT_STAT_METRICS.keys())

    sub = quarterly_df[quarterly_df["company"] == company].sort_values(["year", "quarter_num"])
    rows = []
    for m in metrics:
        if m not in sub.columns:
            continue
        series = sub[m].dropna()
        if series.empty:
            continue
        mean_val = float(series.mean())
        std_val = float(series.std(ddof=1)) if len(series) > 1 else 0.0
        cv_pct = (std_val / abs(mean_val)) * 100 if mean_val != 0 else np.nan
        rows.append({
            "Metric": DEFAULT_STAT_METRICS.get(m, m),
            "Code": m,
            "Quarters (N)": int(len(series)),
            "Mean": mean_val,
            "Std Dev (Sample)": std_val,
            "CV (%)": cv_pct,
            "Min": float(series.min()),
            "Median": float(series.median()),
            "Max": float(series.max()),
        })
    return pd.DataFrame(rows)


def compute_correlation_matrix(
    quarterly_df: pd.DataFrame,
    company: str,
    metrics: List[str] = None,
) -> pd.DataFrame:
    """Compute aligned quarterly Pearson correlation matrix for a company."""
    if metrics is None:
        metrics = [
            "Revenue",
            "Gross_Profit",
            "Operating_Income",
            "Net_Income",
            "EPS_Basic",
            "Operating_Cash_Flow",
            "Free_Cash_Flow",
            "Total_Assets",
            "Total_Liabilities",
        ]
    sub = quarterly_df[quarterly_df["company"] == company].sort_values(["year", "quarter_num"])
    valid_cols = [c for c in metrics if c in sub.columns]
    corr_df = sub[valid_cols].corr(method="pearson")
    short_labels = {
        "Revenue": "Revenue",
        "Gross_Profit": "Gross Profit",
        "Operating_Income": "Operating Inc.",
        "Net_Income": "Net Income",
        "EPS_Basic": "EPS (Basic)",
        "Operating_Cash_Flow": "Operating CF",
        "Free_Cash_Flow": "Free CF",
        "Total_Assets": "Total Assets",
        "Total_Liabilities": "Total Liab.",
        "Shareholders_Equity": "Equity",
    }
    corr_df = corr_df.rename(index=short_labels, columns=short_labels)
    return corr_df


def compute_revenue_net_income_regression(
    quarterly_df: pd.DataFrame,
    company: str,
) -> Tuple[pd.DataFrame, Dict]:
    """
    Fit OLS linear regression: Net_Income = slope * Revenue + intercept
    using strictly quarter-aligned pairs.
    """
    sub = (
        quarterly_df[quarterly_df["company"] == company][["year_quarter", "year", "quarter", "Revenue", "Net_Income"]]
        .dropna()
        .sort_values(["year", "quarter"])
        .reset_index(drop=True)
    )

    if len(sub) < 3:
        return pd.DataFrame(), {"error": "Insufficient paired observations for regression."}

    X = sub[["Revenue"]].values
    y = sub["Net_Income"].values

    reg = LinearRegression()
    reg.fit(X, y)

    slope = float(reg.coef_[0])
    intercept = float(reg.intercept_)
    r_squared = float(reg.score(X, y))
    pearson_r = float(np.corrcoef(sub["Revenue"], sub["Net_Income"])[0, 1])

    sub["Predicted_Net_Income"] = reg.predict(X)
    sub["Residual"] = sub["Net_Income"] - sub["Predicted_Net_Income"]

    sign_str = "+" if intercept >= 0 else "-"
    equation = f"Net Income = {slope:.4f} × Revenue {sign_str} {abs(intercept):.2f}"

    summary = {
        "company": company,
        "n_obs": int(len(sub)),
        "slope": slope,
        "intercept": intercept,
        "r_squared": r_squared,
        "pearson_r": pearson_r,
        "equation": equation,
    }
    return sub, summary