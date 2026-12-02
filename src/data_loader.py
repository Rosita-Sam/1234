from pathlib import Path
from typing import List, Tuple
import pandas as pd
from sqlalchemy import create_engine

ROOT_DIR = Path(__file__).resolve().parent.parent


def _locate_v2_db():
    candidates = [
        ROOT_DIR / "efih_fwry_star_v2.db",
        Path.cwd() / "efih_fwry_star_v2.db",
        Path.home() / "efih_fwry_star_v2.db",
    ]
    for p in candidates:
        if p.exists():
            return p
    for p in Path.home().rglob("efih_fwry_star_v2.db"):
        return p
    return None


def _read_from_v2_star_db() -> Tuple[pd.DataFrame, List[str], List[str]]:
    db_path = _locate_v2_db()
    if db_path is None:
        return pd.DataFrame(), ["efih_fwry_star_v2.db"], ["Database efih_fwry_star_v2.db not found."]

    engine = create_engine(f"sqlite:///{db_path}")
    query = """
    SELECT
        c.company_code AS company,
        c.company_name,
        d.full_date AS period_end_date,
        d.year,
        'Q' || CAST(d.quartal AS TEXT) AS quarter,
        d.quartal AS quarter_num,
        CAST(d.year AS TEXT) || '-Q' || CAST(d.quartal AS TEXT) AS year_quarter,
        i.item_name AS raw_item_name,
        TRIM(CASE WHEN INSTR(i.item_name, '_') > 0 THEN SUBSTR(i.item_name, INSTR(i.item_name, '_') + 1) ELSE i.item_name END) AS line_item,
        i.statement_type,
        i.metric_category,
        f.value
    FROM fact_financials f
    JOIN dim_company c        ON f.company_id = c.company_id
    JOIN dim_date d           ON f.date_id = d.date_id
    JOIN dim_financial_item i ON f.item_id = i.item_id
    ORDER BY d.date_id, c.company_code, i.item_id
    """
    df = pd.read_sql(query, engine)

    df["period_end_date"] = df["period_end_date"].astype(str)
    df["period_dt"] = pd.to_datetime(df["period_end_date"], errors="coerce")
    df["is_year_end"] = df["quarter_num"] == 4

    df["metric_name"] = df["raw_item_name"].apply(
        lambda s: s.split("_", 1)[1].strip().replace(" ", "_") if "_" in str(s) else str(s).strip().replace(" ", "_")
    )

    def _fix_stmt(row):
        low = str(row["raw_item_name"]).lower()
        if "income" in low:
            return "Income Statement"
        if "balance" in low:
            return "Balance Sheet"
        if "cash" in low and "flow" in low:
            return "Cash Flow"
        return row["statement_type"]

    df["statement"] = df.apply(_fix_stmt, axis=1)
    df["statement_type"] = df["statement"]

    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["value"]).drop_duplicates(
        subset=["company", "statement", "metric_name", "period_end_date"], keep="first"
    )

    notes = [f"Loaded Star Schema directly from: {db_path}"]
    return df, [], notes


def load_raw_statements(*args, **kwargs) -> Tuple[pd.DataFrame, List[str], List[str]]:
    return _read_from_v2_star_db()


def build_star_schema_sqlite(*args, **kwargs) -> None:
    pass


def query_star_schema(*args, **kwargs) -> pd.DataFrame:
    df, _, _ = _read_from_v2_star_db()
    return df
