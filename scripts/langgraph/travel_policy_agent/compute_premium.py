from __future__ import annotations
from typing import Any, Dict, List, Optional
from datetime import date

from config.config import LoggerConfig
from utils.logging_setup import get_loggers

def _get_module_loggers():
    return get_loggers(LoggerConfig())

def _age_factor(age: int) -> float:
    """
    Returns the age factor used in premium calculation based on traveller's age.
    """
    if age <= 17: return 0.6
    if 18 <= age <= 59: return 1.0
    if 60 <= age <= 69: return 1.35
    if 70 <= age <= 79: return 1.8
    return 2.4 

def _region_daily(region: str) -> Optional[float]:
    """
    Returns the daily base rate for the specified travel region.
    """
    table = {"Domestic": 2.0, "EU": 3.0, "Worldwide": 4.5}
    return table.get(region, None) 

def _annual_base(region: str) -> Optional[int]:
    """
    Returns the annual base rate for the specified travel region.
    """
    table = {"Domestic": 180, "EU": 260, "Worldwide": 380}
    return table.get(region, None)

def _max_days_factor(max_days: int) -> Optional[float]:
    """
    Returns the factor for maximum days per trip in annual policies.
    """
    table = {15: 1.0, 30: 1.2, 45: 1.4}
    return table.get(max_days, None)

def _days_inclusive(start_iso: str, end_iso: str) -> Optional[int]:
    """
    Calculates the number of days between start and end dates (inclusive), capped at 90.
    """
    try:
        y1, m1, d1 = map(int, start_iso.split("-"))
        y2, m2, d2 = map(int, end_iso.split("-"))
        s = date(y1, m1, d1)
        e = date(y2, m2, d2)
        delta = (e - s).days + 1
        if delta < 1:
            return None
        return min(delta, 90) 
    except (TypeError, ValueError):
        return None

def _addons_total(extreme: bool, cancellation: bool, baggage: bool) -> float:
    """
    Calculates the total cost for selected add-ons.
    """
    total = 0.0
    if extreme:
        total += 60.0
    if cancellation:
        total += 60.0
    if baggage:
        total += 40.0
    return total

def _calc_single(region: str, start_date: str, end_date: str, ages: List[int],
                 add_extreme: bool, add_cancel: bool, add_baggage: bool) -> Optional[Dict[str, Any]]:
    """
    Calculates the premium for a single trip policy.
    """
    rd = _region_daily(region)
    if rd is None:
        return None
    days = _days_inclusive(start_date, end_date)
    if days is None:
        return None
    if not ages:
        return None
    age_factors = [_age_factor(int(a)) for a in ages]
    age_avg = sum(age_factors) / len(age_factors)

    addons = _addons_total(add_extreme, add_cancel, add_baggage)
    base = rd * days * age_avg + addons
    final = max(60, round(base * 1.07))

    return {
        "final": final,
        "base": round(base, 2),
        "addons": round(addons, 2),
        "inputs": {
            "trip_type": "Single",
            "region": region,
            "days": days,
            "annual_base": None,
            "max_days_factor": None,
            "age_factor_avg": round(age_avg, 4),
            "age_factor_top": None,
            "add_on_extreme_sports": bool(add_extreme),
            "add_on_cancellation": bool(add_cancel),
            "add_on_baggage": bool(add_baggage),
        }
    }

def _calc_annual(region: str, max_days: int, ages: List[int],
                 add_extreme: bool, add_cancel: bool, add_baggage: bool) -> Optional[Dict[str, Any]]:
    """
    Calculates the premium for an annual multi-trip policy.
    """
    base0 = _annual_base(region)
    if base0 is None:
        return None
    mdf = _max_days_factor(int(max_days))
    if mdf is None:
        return None
    if not ages:
        return None
    age_top = max(_age_factor(int(a)) for a in ages)

    addons = _addons_total(add_extreme, add_cancel, add_baggage)
    base = base0 * mdf * age_top + addons
    final = max(120, round(base * 1.07))

    return {
        "final": final,
        "base": round(base, 2),
        "addons": round(addons, 2),
        "inputs": {
            "trip_type": "Annual",
            "region": region,
            "days": None,
            "annual_base": base0,
            "max_days_factor": mdf,
            "age_factor_avg": None,
            "age_factor_top": round(age_top, 4),
            "add_on_extreme_sports": bool(add_extreme),
            "add_on_cancellation": bool(add_cancel),
            "add_on_baggage": bool(add_baggage),
        }
    }

def compute_premium(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculates the insurance premium based on the provided policy data.
    Factors may include trip type, destination, duration, traveller ages, and selected add-ons.
    Args:
        data: Dictionary containing policy details and user selections.
    Returns:
        Dict[str, Any]: The result containing the status and, if successful, the calculated premium.
    """
    info_logger, _ = _get_module_loggers()
    info_logger.info(f"compute_premium called with data: {data}")
    trip_type = data.get("trip_type")
    region = data.get("destination_region")
    ages: List[int] = data.get("traveller_ages") or []

    add_extreme = bool(data.get("add_on_extreme_sports", False))
    add_cancel = bool(data.get("add_on_cancellation", False))
    add_baggage = bool(data.get("add_on_baggage", False))

    missing: List[str] = []

    if trip_type not in ("Single", "Annual"):
        missing.append("trip_type")
    if region not in ("Domestic", "EU", "Worldwide"):
        missing.append("destination_region")
    if not ages:
        missing.append("traveller_ages")

    if trip_type == "Single":
        if not data.get("start_date"): missing.append("start_date")
        if not data.get("end_date"):   missing.append("end_date")
    elif trip_type == "Annual":
        raw_max_days = data.get("max_days_per_trip")
        try:
            max_days = int(raw_max_days)
        except (TypeError, ValueError):
            max_days = None
        if max_days not in (15, 30, 45):
            missing.append("max_days_per_trip")
    else:
        return {"status": "UNSUPPORTED"}

    if missing:
        return {"status": "NEEDS_FIX", "missing": missing}

    if trip_type == "Single":
        quote = _calc_single(
            region=region,
            start_date=data["start_date"],
            end_date=data["end_date"],
            ages=[int(x) for x in ages],
            add_extreme=add_extreme,
            add_cancel=add_cancel,
            add_baggage=add_baggage,
        )
    else:
        quote = _calc_annual(
            region=region,
            max_days=int(data["max_days_per_trip"]),
            ages=[int(x) for x in ages],
            add_extreme=add_extreme,
            add_cancel=add_cancel,
            add_baggage=add_baggage,
        )

    if quote is None:
        return {"status": "NEEDS_FIX", "missing": ["inputs_inconsistent"]}

    return {"status": "OK", "quote": quote}
