#!/usr/bin/env python3
"""Sim tests for suspense-account-detector (no server, no LLM)."""
import sys
import suspense_engine as E

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def main():
    inp = {"as_of": "2026-11-13", "entries": [
        {"description": "Unknown bank receipt", "account": "Suspense account", "amount": 25000, "date": "2026-08-01", "status": "unmatched"},
        {"description": "Vendor advance unclear", "account": "Advances", "amount": 50000, "date": "2026-10-20", "status": "unclassified"},
        {"description": "Round-figure adjustment", "account": "Suspense account", "amount": 10000, "date": "2026-11-05", "status": "suspense"},
        {"description": "Office rent", "account": "Rent expense", "amount": 15000, "date": "2026-11-01", "status": "matched"},
        {"description": "Old unreconciled item", "account": "Suspense account", "amount": 7500, "date": "2026-05-15", "status": "unmatched"},
    ]}
    r = E.build(E.parse_inputs(inp))
    check("flagged 4 of 5", r["flagged_count"] == 4 and r["total_entries"] == 5, str(r["flagged_count"]))
    check("matched rent not flagged", all(f["description"] != "Office rent" for f in r["flagged"]))
    check("exposure 92500", r["total_exposure"] == 92500.0, str(r["total_exposure"]))
    check("oldest first", r["flagged"][0]["description"] == "Old unreconciled item")
    check("old item age 182", r["flagged"][0]["age_days"] == 182, str(r["flagged"][0]["age_days"]))
    check("old item bucket over 90", r["flagged"][0]["bucket"] == "over 90 days")
    check("over-90 count 2", r["aged_over_90_count"] == 2, str(r["aged_over_90_count"]))
    check("over-90 amount 32500", r["aged_over_90_amount"] == 32500.0, str(r["aged_over_90_amount"]))
    check("bucket 0-30 has 2", r["buckets"]["0-30 days"]["count"] == 2, str(r["buckets"]))
    check("round figure reason", any("round figure" in " ".join(f["reasons"]) for f in r["flagged"] if f["description"] == "Round-figure adjustment"))
    check("suspense-account reason", any("parked in a suspense account" in f["reasons"] for f in r["flagged"]))
    check("actions = flagged", len(r["actions"]) == 4)
    check("high priority for >90", any(a["priority"] == "high" for a in r["actions"]))
    check("no action auto-writes-off", all("automatically write off" not in a["action"].lower() and "auto-write-off" not in a["action"].lower().replace("never auto-write-off", "") for a in r["actions"]))
    check("over-90 actions carry approval gate", all("approval note" in a["action"] for a in r["actions"] if a["priority"] == "high"))
    # boundary: exactly 90 days is not >90
    r2 = E.build(E.parse_inputs({"as_of": "2026-11-13", "entries": [
        {"description": "Edge 90", "account": "Suspense", "amount": 100, "date": "2026-08-15", "status": "matched"},
        {"description": "Edge 91", "account": "Other", "amount": 100, "date": "2026-08-14", "status": "matched"}]}))
    by = {f["description"]: f for f in r2["flagged"]}
    check("90-day item not aged-flagged", "aged 90 days (>90)" not in " ".join(by["Edge 90"]["reasons"]))
    check("91-day item aged-flagged", any("aged 91 days" in x for x in by["Edge 91"]["reasons"]))
    # validation
    for bad_in, why in [({"entries": []}, "empty"), ({"as_of": "2026-13-01", "entries": [{"description": "x", "account": "a", "amount": 1, "date": "2026-01-01"}]}, "bad as_of"),
                        ({"as_of": "2026-11-13", "entries": [{"description": "", "account": "a", "amount": 1, "date": "2026-01-01"}]}, "no desc"),
                        ({"as_of": "2026-11-13", "entries": [{"description": "x", "account": "a", "amount": -1, "date": "2026-01-01"}]}, "negative")]:
        try:
            E.parse_inputs(bad_in)
            check("rejects " + why, False)
        except ValueError:
            check("rejects " + why, True)
    check("export has exposure", "92500.00" in E.export_text(r, "md"))
    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
