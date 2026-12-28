import re
import json
from pathlib import Path
from typing import Dict, Any, Optional
import pandas as pd
from langchain_core.tools import tool

from src.ingestion import BASE_DIR, POLICY_DIR
from src.embeddings import search_policy

EMPLOYEES_CSV = BASE_DIR / "data" / "employees.csv"


def _load_employees_df() -> pd.DataFrame:
    if not EMPLOYEES_CSV.exists():
        raise FileNotFoundError(f"Employee dataset missing at {EMPLOYEES_CSV}")
    df = pd.read_csv(EMPLOYEES_CSV)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def _find_col(df: pd.DataFrame, candidates: list) -> Optional[str]:
    for c in candidates:
        if c in df.columns:
            return c
    return None


def _get_country_policy_limit(country: str) -> Dict[str, Any]:
    """Dynamically extract standard ride limits from policy files with safe defaults."""
    country_norm = (country or "India").strip().lower()
    if country_norm in ("us", "usa", "united states"):
        pfile = POLICY_DIR / "travel_policy_us.txt"
        limit = 75.0
        if pfile.exists():
            txt = pfile.read_text(encoding="utf-8", errors="ignore")
            matches = re.findall(
                r"(?:standard|individual|per[- ]trip|ride)[^\n$0-9]{0,40}(?:\$|USD\s*)(\d+(?:,\d{3})*(?:\.\d+)?)",
                txt,
                flags=re.IGNORECASE,
            )
            if matches:
                limit = float(matches[0].replace(",", ""))
        return {"limit": limit, "currency": "USD", "source": "travel_policy_us.txt"}

    pfile = POLICY_DIR / "travel_policy_india.txt"
    limit = 2000.0
    if pfile.exists():
        txt = pfile.read_text(encoding="utf-8", errors="ignore")
        matches = re.findall(
            r"(?:standard|individual|per[- ]trip|ride)[^\n₹0-9]{0,40}(?:₹|INR\s*|Rs\.?\s*)(\d+(?:,\d{3})*(?:\.\d+)?)",
            txt,
            flags=re.IGNORECASE,
        )
        if matches:
            limit = float(matches[0].replace(",", ""))
    return {"limit": limit, "currency": "INR", "source": "travel_policy_india.txt"}


def lookup_employee_raw(employee_id: str) -> Dict[str, Any]:
    """Core Python lookup used by LangChain tools, Flask profile endpoint, and MCP."""
    if not employee_id or not str(employee_id).strip():
        return {"found": False, "error": "Employee ID cannot be empty."}

    emp_key = str(employee_id).strip().upper()
    try:
        df = _load_employees_df()
    except FileNotFoundError as exc:
        return {"found": False, "error": str(exc)}

    id_col = _find_col(df, ["employee_id", "emp_id", "id"]) or df.columns[0]
    match = df[df[id_col].astype(str).str.strip().str.upper() == emp_key]

    if match.empty:
        return {
            "found": False,
            "employee_id": emp_key,
            "status": "Unknown Employee",
            "eligible": False,
            "error": f"Employee ID '{emp_key}' was not found in company records.",
        }

    row = match.iloc[0].to_dict()
    country_col = _find_col(df, ["country", "location", "region"])
    type_col = _find_col(df, ["employee_type", "employment_type", "type", "role"])
    dept_col = _find_col(df, ["department", "dept", "team"])
    name_col = _find_col(df, ["name", "employee_name", "full_name"])
    elig_col = _find_col(df, ["eligibility_status", "eligible", "status", "travel_eligible"])

    raw_status = str(row.get(elig_col, "Eligible")).strip() if elig_col else "Eligible"
    lower_status = raw_status.lower()
    is_eligible = lower_status in ("eligible", "yes", "true", "active", "approved", "1") or (
        "eligible" in lower_status and "not" not in lower_status and "in" not in lower_status[:3]
    )

    return {
        "found": True,
        "employee_id": emp_key,
        "name": str(row.get(name_col, emp_key)) if name_col else emp_key,
        "status": "Eligible" if is_eligible else f"Not Eligible ({raw_status})",
        "raw_status": raw_status,
        "eligible": is_eligible,
        "country": str(row.get(country_col, "India")) if country_col else "India",
        "employee_type": str(row.get(type_col, "Full-Time")) if type_col else "Full-Time",
        "department": str(row.get(dept_col, "Operations")) if dept_col else "Operations",
        "policy_source": "employee_eligibility.txt",
    }


def validate_trip_raw(
    employee_id: str,
    trip_type: str,
    amount: float,
    time: str = "12:00",
) -> Dict[str, Any]:
    """Validate an employee's trip against eligibility, country limits, trip type, and time."""
    try:
        numeric_amount = float(amount)
    except (TypeError, ValueError):
        return {"status": "Error", "reason": "Trip amount must be a valid number."}

    if numeric_amount <= 0:
        return {"status": "Error", "reason": "Trip amount must be greater than zero."}

    emp = lookup_employee_raw(employee_id)
    if not emp.get("found"):
        return {
            "status": "Rejected",
            "reason": emp.get("error", f"Unknown employee ID: {employee_id}"),
            "sources": ["employee_eligibility.txt"],
        }

    if not emp.get("eligible"):
        return {
            "employee_id": emp["employee_id"],
            "country": emp["country"],
            "status": "Not Allowed",
            "reason": (
                f"Employee {emp['employee_id']} ({emp['employee_type']}) has status "
                f"'{emp['raw_status']}' and is not eligible for business travel."
            ),
            "reimbursable_amount": 0.0,
            "excess_amount": numeric_amount,
            "sources": ["employee_eligibility.txt"],
        }

    limit_info = _get_country_policy_limit(emp["country"])
    policy_limit = limit_info["limit"]
    currency = limit_info["currency"]
    sources = [limit_info["source"]]

    trip_type_clean = (trip_type or "Business").strip().lower()
    if "airport" in trip_type_clean:
        sources.append("airport_policy.txt")

    is_late_night = False
    if time and ":" in str(time):
        try:
            hour = int(str(time).strip().split(":")[0])
            if hour >= 22 or hour < 6:
                is_late_night = True
        except ValueError:
            pass

    reasons = []
    status = "Approved"

    if numeric_amount > policy_limit:
        status = "Needs Approval"
        sources.append("approval_policy.txt")
        reasons.append(
            f"The trip amount ({currency} {numeric_amount:,.2f}) exceeds the standard "
            f"{emp['country']} policy limit of {currency} {policy_limit:,.2f}."
        )
    else:
        reasons.append(
            f"The trip amount ({currency} {numeric_amount:,.2f}) is within the standard "
            f"{emp['country']} policy limit of {currency} {policy_limit:,.2f}."
        )

    if is_late_night:
        reasons.append(f"Late-night travel ({time}) noted; adhere to late-night safety/approval rules.")

    reimb = calculate_reimbursement_raw(numeric_amount, policy_limit, currency)

    return {
        "employee_id": emp["employee_id"],
        "country": emp["country"],
        "trip_type": trip_type,
        "time": time,
        "currency": currency,
        "trip_amount": numeric_amount,
        "policy_limit": policy_limit,
        "status": status,
        "reason": " ".join(reasons),
        "reimbursable_amount": reimb["reimbursable_amount"],
        "amount_requiring_review": reimb["amount_requiring_review"],
        "sources": list(dict.fromkeys(sources)),
    }


def calculate_reimbursement_raw(
    trip_amount: float, policy_limit: float, currency: str = "INR"
) -> Dict[str, Any]:
    """Calculate standard reimbursable amount and excess requiring manager review."""
    try:
        amt = float(trip_amount)
        lim = float(policy_limit)
    except (TypeError, ValueError):
        return {"error": "trip_amount and policy_limit must be numeric values."}

    if amt < 0 or lim < 0:
        return {"error": "Amounts cannot be negative."}

    reimbursable = min(amt, lim)
    review_amount = max(0.0, amt - lim)

    return {
        "currency": currency.upper(),
        "trip_amount": round(amt, 2),
        "policy_limit": round(lim, 2),
        "reimbursable_amount": round(reimbursable, 2),
        "amount_requiring_review": round(review_amount, 2),
        "sources": ["expense_policy.txt", "approval_policy.txt"],
    }


# --- LangChain Tool Schemas for Agent Decision-Making ---

@tool
def search_company_policy(query: str) -> str:
    """Search official company travel policies (limits, airport rides, late-night travel, expenses, cancellations, approvals, eligibility)."""
    hits = search_policy(query, top_k=3)
    if not hits:
        return json.dumps({"matches": [], "note": "No matching policy documents found."})
    return json.dumps({"matches": hits}, indent=2)


@tool
def check_employee_eligibility(employee_id: str) -> str:
    """Check whether an employee (e.g., EMP001, EMP002) is eligible for corporate Uber business travel, returning status, country, type, and department."""
    return json.dumps(lookup_employee_raw(employee_id), indent=2)


@tool
def validate_trip(
    employee_id: str,
    trip_type: str,
    amount: float,
    time: str = "12:00",
) -> str:
    """Validate a proposed trip for a specific employee ID given trip_type (e.g., 'Airport', 'Office', 'Client'), numeric amount, and 24h time (e.g., '22:30')."""
    return json.dumps(validate_trip_raw(employee_id, trip_type, amount, time), indent=2)


@tool
def calculate_reimbursement(
    trip_amount: float,
    policy_limit: float,
    currency: str = "INR",
) -> str:
    """Calculate the standard reimbursable amount and any excess amount requiring manager approval."""
    return json.dumps(calculate_reimbursement_raw(trip_amount, policy_limit, currency), indent=2)


AGENT_TOOLS = [
    search_company_policy,
    check_employee_eligibility,
    validate_trip,
    calculate_reimbursement,
]