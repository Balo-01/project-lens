from __future__ import annotations

import json
import os
import pathlib
import time
import uuid
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from config.config import TravelAgentConfig


def _wrap(text: str, max_w: float, size: int = 11) -> List[str]:
    words = str(text).split()
    if not words:
        return []
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if stringWidth(test, TravelAgentConfig.FONT, size) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _make_policy_id(prefix: str = "TPL") -> str:
    ts = time.strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:4].upper()
    return f"{prefix}-{ts}-{suffix}"


def _generate_demo_policy_pdf(base_dir: str, data: Dict[str, Any], quote: Dict[str, Any]) -> str:
    os.makedirs(base_dir, exist_ok=True)
    inputs = quote.get("inputs", {}) or {}
    policy_id = inputs.get("policy_id") or f"TPL-{time.strftime('%Y%m%d')}-{os.urandom(2).hex().upper()}"

    c = canvas.Canvas(os.path.join(base_dir, f"{policy_id}.pdf"), pagesize=A4)
    width, height = A4
    x0, y = TravelAgentConfig.MARGIN, height - TravelAgentConfig.MARGIN

    def _yes_no(v):
        return "Yes" if bool(v) else "No"

    def gap(px=TravelAgentConfig.SECTION_GAP):
        nonlocal y
        y -= px

    def _fmt_money(x, currency=""):
        try:
            return f"{currency}{float(x):.2f}"
        except Exception:
            return str(x)

    def header():
        nonlocal y
        c.setFont("Helvetica-Bold", 20)
        c.drawString(x0, y, f"Policy {policy_id}")
        y -= 4
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.grey)
        c.drawRightString(width - TravelAgentConfig.MARGIN, y, time.strftime("Generated on %Y-%m-%d %H:%M"))
        c.setFillColor(colors.black)
        y -= TravelAgentConfig.HEADER_GAP

    def section(title: str, first=False):
        nonlocal y
        if not first:
            gap()
        c.setFont("Helvetica-Bold", 13)
        c.drawString(x0, y, title)
        y -= 6
        c.setStrokeColor(colors.lightgrey)
        c.line(x0, y, width - TravelAgentConfig.MARGIN, y)
        y -= 12

    def kv(label: str, value):
        nonlocal y
        label_txt = f"{label}: "
        lab_font, lab_size = "Helvetica-Bold", 11
        val_font, val_size = "Helvetica", 11
        lab_w = stringWidth(label_txt, lab_font, lab_size)
        max_val_w = (width - TravelAgentConfig.MARGIN) - (x0 + lab_w)

        c.setFont(lab_font, lab_size)
        c.drawString(x0, y, label_txt)
        c.setFont(val_font, val_size)
        v = ", ".join(map(str, value)) if isinstance(value, (list, tuple)) else (value if value not in (None, "") else "-")
        lines = _wrap(str(v), max_val_w, val_size) or ["-"]
        c.drawString(x0 + lab_w, y, lines[0])
        y -= TravelAgentConfig.LINE_H
        for extra in lines[1:]:
            c.drawString(x0 + lab_w, y, extra)
            y -= TravelAgentConfig.LINE_H

    def paragraph(text: str):
        nonlocal y
        c.setFont("Helvetica", 11)
        for ln in _wrap(text, width - 2 * TravelAgentConfig.MARGIN):
            c.drawString(x0, y, ln)
            y -= TravelAgentConfig.LINE_H

    def footer_once():
        c.setFont("Helvetica", 9)
        c.setFillColor(colors.grey)
        c.drawRightString(width - TravelAgentConfig.MARGIN, TravelAgentConfig.FOOTER_Y, f"Page {c.getPageNumber()}")
        c.setFillColor(colors.black)

    header()

    section("Collected Data", first=True)
    trip_type = inputs.get("trip_type") or data.get("trip_type")
    region = inputs.get("region") or data.get("destination_region")
    kv("Trip type", trip_type or "-")
    kv("Region", region or "-")
    if trip_type == "Single":
        kv("Start date", data.get("start_date") or "-")
        kv("End date", data.get("end_date") or "-")
    else:
        kv("Max days per trip", data.get("max_days_per_trip") or "-")
    kv("Traveller ages", data.get("traveller_ages") or "-")
    kv("Add-on: Extreme sports", _yes_no(inputs.get("add_on_extreme_sports")))
    kv("Add-on: Cancellation", _yes_no(inputs.get("add_on_cancellation")))
    kv("Add-on: Baggage", _yes_no(inputs.get("add_on_baggage")))
    kv("Contact name", data.get("contact_name") or "-")
    kv("Contact email", data.get("contact_email") or "-")
    kv("Contact phone", data.get("contact_phone") or "-")
    if data.get("broker_name"):
        kv("Broker name", data.get("broker_name"))
    if data.get("broker_email"):
        kv("Broker email", data.get("broker_email"))
    section("Price Details")
    if trip_type == "Single":
        if inputs.get("days") is not None:
            kv("Days", inputs["days"])
        if inputs.get("age_factor_avg") is not None:
            kv("Age avg factor", inputs["age_factor_avg"])
    else:
        if inputs.get("annual_base") is not None:
            kv("Annual base", inputs["annual_base"])
        if inputs.get("max_days_factor") is not None:
            kv("Max days factor", inputs["max_days_factor"])
        if inputs.get("age_factor_top") is not None:
            kv("Age top factor", inputs["age_factor_top"])

    section("Totals")
    kv("Add-ons total", _fmt_money(quote.get("addons", 0.0), currency=TravelAgentConfig.CURRENCY))
    kv("Base", _fmt_money(quote.get("base", 0.0), currency=TravelAgentConfig.CURRENCY))
    kv("Final premium", _fmt_money(quote.get("final", 0.0), currency=TravelAgentConfig.CURRENCY))

    section("Disclaimer")
    paragraph(TravelAgentConfig.DISCLAIMER)

    footer_once()
    c.save()
    return os.path.abspath(c._filename)


def save_policy_snapshot(state: dict) -> str:
    pathlib.Path(TravelAgentConfig.OUT_DIR).mkdir(exist_ok=True)

    data = state.get("data") or {}
    quote = state.get("quote") or {}
    policy_id = quote.get("policy_id") or str(uuid.uuid4())

    snapshot = {
        "policy_id": policy_id,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "data": data,
        "quote": quote,
    }

    json_path = f"{TravelAgentConfig.OUT_DIR}/{policy_id}_snapshot.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    return json_path
