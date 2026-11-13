#!/usr/bin/env python3
"""Suspense Account Detector — 270 item #28.

Journal/ledger entries -> detects entries parked in suspense (unmatched,
unclassified, round-figure, aged >90 days), ages them, quantifies total
suspense exposure, and produces a clearance action list (match to account /
write off with approval note — NEVER auto-writes-off).
All figures come from the user's own inputs.
"""
import datetime

BUCKETS = ("0-30 days", "31-60 days", "61-90 days", "over 90 days")


def _num(v, field):
    if v in (None, ""):
        return 0.0
    try:
        n = float(v)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % field)
    if n < 0:
        raise ValueError("%s cannot be negative" % field)
    return n


def _date(v, field):
    if not isinstance(v, str) or not v.strip():
        raise ValueError("%s must be YYYY-MM-DD" % field)
    try:
        return datetime.date.fromisoformat(v.strip())
    except ValueError:
        raise ValueError("%s must be a valid YYYY-MM-DD date" % field)


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    if payload.get("__bad__"):
        raise ValueError("unknown fields")
    as_of = _date(payload.get("as_of") or datetime.date.today().isoformat(), "as_of")
    entries = payload.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("entries must be a non-empty list")
    if len(entries) > 1000:
        raise ValueError("at most 1000 entries")
    clean = []
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            raise ValueError("entry %d must be an object" % (i + 1))
        desc = str(e.get("description", "") or "").strip()
        if not desc:
            raise ValueError("entry %d: description required" % (i + 1))
        account = str(e.get("account", "") or "").strip()
        status = str(e.get("status", "") or "").strip().lower()
        if status and status not in ("matched", "unmatched", "unclassified", "suspense"):
            raise ValueError("entry %d: status must be matched/unmatched/unclassified/suspense" % (i + 1))
        clean.append({"description": desc[:200], "account": account[:200],
                      "amount": _num(e.get("amount"), "amount"),
                      "date": _date(e.get("date"), "date").isoformat(),
                      "status": status or "unmatched"})
    return {"as_of": as_of.isoformat(), "entries": clean}


def _bucket(age):
    if age <= 30:
        return BUCKETS[0]
    if age <= 60:
        return BUCKETS[1]
    if age <= 90:
        return BUCKETS[2]
    return BUCKETS[3]


def build(inp):
    as_of = datetime.date.fromisoformat(inp["as_of"])
    flagged = []
    for e in inp["entries"]:
        d = datetime.date.fromisoformat(e["date"])
        age = (as_of - d).days
        if age < 0:
            age = 0
        reasons = []
        if "suspense" in e["account"].lower():
            reasons.append("parked in a suspense account")
        if e["status"] in ("unmatched", "unclassified"):
            reasons.append("status: %s" % e["status"])
        if e["status"] == "suspense":
            reasons.append("status: suspense")
        if e["status"] != "matched" and e["amount"] >= 10000 and e["amount"] % 1000 == 0:
            reasons.append("round figure (Rs %.0f)" % e["amount"])
        if age > 90:
            reasons.append("aged %d days (>90)" % age)
        if reasons:
            flagged.append({"description": e["description"], "account": e["account"],
                            "amount": e["amount"], "date": e["date"], "age_days": age,
                            "bucket": _bucket(age), "reasons": reasons})
    flagged.sort(key=lambda x: -x["age_days"])
    exposure = round(sum(f["amount"] for f in flagged), 2)
    buckets = {b: {"count": 0, "amount": 0.0} for b in BUCKETS}
    for f in flagged:
        buckets[f["bucket"]]["count"] += 1
        buckets[f["bucket"]]["amount"] = round(buckets[f["bucket"]]["amount"] + f["amount"], 2)
    aged_over_90 = [f for f in flagged if f["age_days"] > 90]
    actions = []
    for f in flagged:
        if f["age_days"] > 90:
            actions.append({"description": f["description"], "amount": f["amount"],
                            "action": "Match to the correct account, or write off ONLY with a written approval note — never auto-write-off.",
                            "priority": "high"})
        elif "round figure" in " ".join(f["reasons"]):
            actions.append({"description": f["description"], "amount": f["amount"],
                            "action": "Verify the round figure against source documents, then match to the correct account.",
                            "priority": "medium"})
        else:
            actions.append({"description": f["description"], "amount": f["amount"],
                            "action": "Match to the correct account; if genuinely unidentifiable, escalate for approval before any write-off.",
                            "priority": "medium"})
    return {"title": "Suspense Account Detector — as of %s" % inp["as_of"],
            "as_of": inp["as_of"], "total_entries": len(inp["entries"]),
            "flagged": flagged, "flagged_count": len(flagged),
            "total_exposure": exposure,
            "aged_over_90_count": len(aged_over_90),
            "aged_over_90_amount": round(sum(f["amount"] for f in aged_over_90), 2),
            "buckets": buckets, "actions": actions}


def export_text(r, fmt):
    if fmt == "html":
        rows = "".join("<tr><td>%s</td><td>%s</td><td>%.2f</td><td>%s</td><td>%d</td><td>%s</td></tr>" % (
            f["description"], f["account"], f["amount"], f["date"], f["age_days"],
            "; ".join(f["reasons"])) for f in r["flagged"])
        acts = "".join("<li>[%s] %s — Rs %.2f: %s</li>" % (
            a["priority"], a["description"], a["amount"], a["action"]) for a in r["actions"])
        return ("<!doctype html><html><head><meta charset='utf-8'><title>%s</title></head><body>"
                "<h1>%s</h1><p>Flagged %d of %d entries | Total suspense exposure Rs %.2f | Aged &gt;90 days: %d entries, Rs %.2f</p>"
                "<table border='1'><tr><th>Entry</th><th>Account</th><th>Amount</th><th>Date</th><th>Age</th><th>Reasons</th></tr>%s</table>"
                "<h2>Clearance action list</h2><ul>%s</ul>"
                "<p>Nothing here is written off automatically — every write-off needs a written approval note.</p></body></html>") % (
                    r["title"], r["title"], r["flagged_count"], r["total_entries"], r["total_exposure"],
                    r["aged_over_90_count"], r["aged_over_90_amount"], rows, acts)
    lines = [r["title"], "Flagged %d of %d entries | Total suspense exposure: Rs %.2f" % (
        r["flagged_count"], r["total_entries"], r["total_exposure"]),
        "Aged >90 days: %d entries, Rs %.2f" % (r["aged_over_90_count"], r["aged_over_90_amount"]),
        "", "Description,Account,Amount,Date,AgeDays,Reasons"]
    for f in r["flagged"]:
        lines.append("%s,%s,%.2f,%s,%d,%s" % (f["description"], f["account"], f["amount"],
                                              f["date"], f["age_days"], "; ".join(f["reasons"])))
    lines.append("")
    lines.append("Clearance action list (nothing is auto-written-off):")
    for a in r["actions"]:
        lines.append("[%s] %s — Rs %.2f: %s" % (a["priority"], a["description"], a["amount"], a["action"]))
    return "\n".join(lines) + "\n"
