from pathlib import Path
import re
from typing import List, Tuple
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent


def _normalize_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def _find_excel_files() -> List[Path]:
    search_dirs = [ROOT_DIR, ROOT_DIR / "data", Path.cwd()]
    found: List[Path] = []
    seen = set()
    for d in search_dirs:
        if d.exists() and d.is_dir():
            for f in d.glob("*.xlsx"):
                if f.name.startswith("~$"):
                    continue
                key = f.name.lower()
                if key not in seen:
                    seen.add(key)
                    found.append(f)
    return found


def _detect_company(filename: str) -> Tuple[str, str]:
    low = filename.lower()
    if low.startswith("e_") or "efih" in low or "efinance" in low or "e-finance" in low:
        return "EFIH", "e-Finance"
    if low.startswith("f_") or "fwry" in low or "fawry" in low:
        return "FWRY", "Fawry"
    return "UNKNOWN", filename


def _detect_statement(filename: str) -> str:
    n = _normalize_name(filename)
    if "balance" in n:
        return "Balance Sheet"
    if "cash" in n and "flow" in n:
        return "Cash Flow"
    if "income" in n or "satatement" in n or "statement" in n:
        return "Income Statement"
    return "Other"


def _parse_period(col_name: str):
    s = str(col_name).strip()
    dt = pd.to_datetime(s, errors="coerce")
    if pd.isna(dt):
        m = re.search(r"(20\d{2})\D*Q([1-4])", s, re.IGNORECASE)
        if m:
            year = int(m.group(1))
            q = int(m.group(2))
            month_map = {1: 3, 2: 6, 3: 9, 4: 12}
            dt = pd.Timestamp(year=year, month=month_map[q], day=1) + pd.offsets.MonthEnd(0)
    if pd.isna(dt):
        return None
    year = int(dt.year)
    q = int((dt.month - 1) // 3 + 1)
    return {
        "period_end_date": dt.strftime("%Y-%m-%d"),
        "period_dt": dt,
        "year": year,
        "quarter_num": q,
        "quarter": f"Q{q}",
        "year_quarter": f"{year}-Q{q}",
        "is_year_end": q == 4,
    }


def _read_excel_statements() -> Tuple[pd.DataFrame, List[str], List[str]]:
    files = _find_excel_files()
    if not files:
        return pd.DataFrame(), ["No .xlsx files found"], ["No Excel files detected in repo."]

    frames: List[pd.DataFrame] = []
    notes: List[str] = []

    for path in files:
        company_code, company_name = _detect_company(path.name)
        stmt_type = _detect_statement(path.name)
        if company_code == "UNKNOWN" or stmt_type == "Other":
            continue

        try:
            excel_file = pd.ExcelFile(path)
        except Exception as exc:
            notes.append(f"Failed reading {path.name}: {exc}")
            continue

        file_rows = 0
        for sheet in excel_file.sheet_names:
            try:
                raw = pd.read_excel(path, sheet_name=sheet)
            except Exception:
                continue
            if raw is None or raw.empty or len(raw.columns) < 2:
                continue

            item_col = raw.columns[0]
            period_cols = {}
            for c in raw.columns[1:]:
                p_info = _parse_period(c)
                if p_info is not None:
                    period_cols[c] = p_info

            if not period_cols:
                continue

            for _, row in raw.iterrows():
                item_val = row[item_col]
                if pd.isna(item_val) or str(item_val).strip() == "":
                    continue
                line_item = str(item_val).strip()
                raw_item_name = f"{stmt_type.lower()}_{line_item}"
                metric_name = _normalize_name(line_item)

                for col_c, p_info in period_cols.items():
                    val = pd.to_numeric(row[col_c], errors="coerce")
                    if pd.isna(val):
                        continue
                    frames.append(
                        {
                            "company": company_code,
                            "company_name": company_name,
                            "period_end_date": p_info["period_end_date"],
                            "period_dt": p_info["period_dt"],
                            "year": p_info["year"],
                            "quarter": p_info["quarter"],
                            "quarter_num": p_info["quarter_num"],
                            "year_quarter": p_info["year_quarter"],
                            "is_year_end": p_info["is_year_end"],
                            "raw_item_name": raw_item_name,
                            "line_item": line_item,
                            "metric_name": metric_name,
                            "statement_type": stmt_type,
                            "statement": stmt_type,
                            "metric_category": stmt_type,
                            "value": float(val),
                        }
                    )
                    file_rows += 1

        notes.append(f"Loaded {file_rows} rows from {path.name} -> {company_code} | {stmt_type}")

    if not frames:
        return pd.DataFrame(), ["Parsed 0 rows from Excel files"], notes

    df = pd.DataFrame(frames).drop_duplicates(
        subset=["company", "statement", "line_item", "period_end_date"], keep="first"
    )
    return df, [], notes


def load_raw_statements(*args, **kwargs) -> Tuple[pd.DataFrame, List[str], List[str]]:
    return _read_excel_statements()


def build_star_schema_sqlite(raw_long: pd.DataFrame, *args, **kwargs):
    return raw_long


def query_star_schema(db_or_df, *args, **kwargs) -> pd.DataFrame:
    if isinstance(db_or_df, pd.DataFrame):
        return db_or_df
    df, _, _ = _read_excel_statements()
    return df
