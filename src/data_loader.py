from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent


def _norm(val: Any) -> str:
    s = str(val).lower().replace("&", " and ").replace("'", "")
    return "_".join("".join(ch if ch.isalnum() else " " for ch in s).split())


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
    return sorted(found, key=lambda p: p.name.lower())


def _detect_company(filename: str) -> Tuple[str, str]:
    low = filename.lower()
    if re.search(r"(^|[^a-z])(e|efih|efinance|e_finance)([^a-z]|$)", low):
        return "EFIH", "e-Finance"
    if re.search(r"(^|[^a-z])(f|fwry|fawry)([^a-z]|$)", low):
        return "FWRY", "Fawry"
    return "UNKNOWN", filename


def _detect_statement(filename: str, text_hint: str = "") -> Optional[str]:
    combined = _norm(f"{filename} {text_hint}")
    if "balance" in combined or re.search(r"(^|_)bs($|_)", combined):
        return "Balance Sheet"
    if ("cash" in combined and "flow" in combined) or re.search(r"(^|_)cf($|_)", combined):
        return "Cash Flow"
    if "income" in combined or "satatement" in combined or "statement" in combined or re.search(r"(^|_)pnl($|_)", combined):
        return "Income Statement"
    return None


def _parse_period(val: Any) -> Optional[Dict[str, Any]]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None

    dt: Any = pd.NaT

    if isinstance(val, (pd.Timestamp,)):
        dt = val
    elif isinstance(val, (int, float)):
        # Accept clean 4-digit financial years (2000..2030) as year-end Q4
        if isinstance(val, int) or (isinstance(val, float) and float(val).is_integer()):
            yr = int(val)
            if 2000 <= yr <= 2030:
                dt = pd.Timestamp(year=yr, month=12, day=31)
    else:
        s = str(val).strip()
        if not s or s.lower() in {"nan", "none", "nat", "total", "ytd", "fy", "annual"}:
            return None

        # Match YYYY-Qn / YYYYQn / Qn YYYY / Qn-YYYY
        m = re.search(r"\b(20\d{2})\s*[-_/ ]?\s*Q([1-4])\b", s, re.IGNORECASE)
        if m:
            year, q = int(m.group(1)), int(m.group(2))
            month_end = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}[q]
            dt = pd.to_datetime(f"{year}-{month_end}", errors="coerce")
        else:
            m2 = re.search(r"\bQ([1-4])\s*[-_/ ]?\s*(20\d{2})\b", s, re.IGNORECASE)
            if m2:
                q, year = int(m2.group(1)), int(m2.group(2))
                month_end = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}[q]
                dt = pd.to_datetime(f"{year}-{month_end}", errors="coerce")
            elif re.fullmatch(r"20\d{2}", s):
                dt = pd.Timestamp(year=int(s), month=12, day=31)
            else:
                parsed = pd.to_datetime(s, errors="coerce")
                if not pd.isna(parsed) and 2000 <= int(parsed.year) <= 2030:
                    dt = parsed

    if pd.isna(dt):
        return None

    year = int(dt.year)
    if year < 2000 or year > 2030:
        return None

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


def _to_float(val: Any) -> Optional[float]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (int, float)):
        num = float(val)
        return None if pd.isna(num) else num
    s = str(val).strip()
    if not s or s in {"-", "--", "—", "N/A", "n/a", "NA", "na", ""}:
        return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1].strip()
    s = re.sub(r"[^\d.\-+eE]", "", s)
    if not s or s in {".", "-", "+"}:
        return None
    try:
        num = float(s)
        return -num if neg else num
    except ValueError:
        return None


def _extract_rows_from_grid(
    grid: pd.DataFrame,
    company_code: str,
    company_name: str,
    default_stmt: str,
) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    if grid is None or grid.empty:
        return records

    n_rows, n_cols = grid.shape
    best_header_row = 0
    best_period_cols: Dict[int, Dict[str, Any]] = {}

    for r in range(min(n_rows, 20)):
        p_cols: Dict[int, Dict[str, Any]] = {}
        for c in range(n_cols):
            p_info = _parse_period(grid.iat[r, c])
            if p_info is not None:
                p_cols[c] = p_info
        if len(p_cols) > len(best_period_cols):
            best_period_cols = p_cols
            best_header_row = r

    if best_period_cols:
        period_col_set = set(best_period_cols.keys())
        candidate_item_cols = [c for c in range(n_cols) if c not in period_col_set]
        if not candidate_item_cols:
            candidate_item_cols = [0]

        for r in range(best_header_row + 1, n_rows):
            line_item = ""
            for ic in candidate_item_cols:
                v = grid.iat[r, ic]
                if v is not None and not (isinstance(v, float) and pd.isna(v)):
                    txt = str(v).strip()
                    if txt and _parse_period(txt) is None and _to_float(txt) is None:
                        line_item = txt
                        break
            if not line_item:
                continue

            stmt = default_stmt
            for c, p_info in best_period_cols.items():
                val = _to_float(grid.iat[r, c])
                if val is None:
                    continue
                records.append(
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
                        "raw_item_name": f"{stmt.lower()}_{line_item}",
                        "line_item": line_item,
                        "metric_name": _norm(line_item),
                        "statement_type": stmt,
                        "statement": stmt,
                        "metric_category": stmt,
                        "value": val,
                    }
                )
        return records

    period_rows: Dict[int, Dict[str, Any]] = {}
    for r in range(n_rows):
        for c in range(min(n_cols, 3)):
            p_info = _parse_period(grid.iat[r, c])
            if p_info is not None:
                period_rows[r] = p_info
                break

    if period_rows:
        header_candidates = [r for r in range(n_rows) if r not in period_rows]
        for c in range(n_cols):
            line_item = ""
            for hr in header_candidates:
                v = grid.iat[hr, c]
                if v is not None and not (isinstance(v, float) and pd.isna(v)):
                    txt = str(v).strip()
                    if txt and _parse_period(txt) is None and _to_float(txt) is None:
                        line_item = txt
                        break
            if not line_item:
                continue

            stmt = default_stmt
            for r, p_info in period_rows.items():
                val = _to_float(grid.iat[r, c])
                if val is None:
                    continue
                records.append(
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
                        "raw_item_name": f"{stmt.lower()}_{line_item}",
                        "line_item": line_item,
                        "metric_name": _norm(line_item),
                        "statement_type": stmt,
                        "statement": stmt,
                        "metric_category": stmt,
                        "value": val,
                    }
                )

    return records


def _read_excel_statements() -> Tuple[pd.DataFrame, List[str], List[str]]:
    files = _find_excel_files()
    if not files:
        return pd.DataFrame(), ["No .xlsx files found"], ["No Excel files detected in repository."]

    all_records: List[Dict[str, Any]] = []
    notes: List[str] = []

    for path in files:
        file_company_code, file_company_name = _detect_company(path.name)
        file_stmt = _detect_statement(path.name)

        try:
            xl = pd.ExcelFile(path)
        except Exception as exc:
            notes.append(f"Error opening {path.name}: {exc}")
            continue

        file_count = 0
        for sheet in xl.sheet_names:
            c_code, c_name = file_company_code, file_company_name
            if c_code == "UNKNOWN":
                c_code, c_name = _detect_company(sheet)
            stmt = file_stmt or _detect_statement(sheet)
            if c_code == "UNKNOWN" or stmt is None:
                continue

            try:
                grid = pd.read_excel(path, sheet_name=sheet, header=None)
            except Exception:
                continue

            recs = _extract_rows_from_grid(grid, c_code, c_name, stmt)
            all_records.extend(recs)
            file_count += len(recs)

        notes.append(f"{path.name}: {file_count} records")

    if not all_records:
        return pd.DataFrame(), ["No records parsed from Excel files"], notes

    df = pd.DataFrame(all_records)
    df = df.dropna(subset=["value", "period_dt"]).drop_duplicates(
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
