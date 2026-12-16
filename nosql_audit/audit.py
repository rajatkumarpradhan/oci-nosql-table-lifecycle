"""Audit an OCI NoSQL table's lifecycle settings.

A NoSQL table is cheap to create and easy to leave running in the wrong shape:
provisioned capacity far above what the workload uses, on-demand capacity that
silently bills per request, no TTL on a table that was meant to expire rows,
and indexes nobody drops. The auditor reads a small JSON document describing
the table and reports those cases.

Offline: reads JSON, never calls OCI.

Document shape:

  {"name": "events", "capacity_mode": "PROVISIONED",
   "max_read_units": 50, "max_write_units": 50, "max_storage_in_gbs": 25,
   "ttl_days": 30, "retention_required": true,
   "indexes": [{"name": "by_user", "keys": ["userId"]}]}

NOTE: the bundled sample is simulated, hand-written data, not an OCI export.
"""

import json
import sys

CAPACITY_MODES = ("PROVISIONED", "ON_DEMAND")
MAX_READ_UNITS = 1000
MAX_WRITE_UNITS = 1000
MAX_INDEXES = 5


def validate_capacity(doc):
    """Return problems with the capacity settings."""
    problems = []
    mode = doc.get("capacity_mode")
    if mode not in CAPACITY_MODES:
        problems.append("capacity_mode %r must be PROVISIONED or ON_DEMAND" % (mode,))
        return problems
    read_units = doc.get("max_read_units")
    write_units = doc.get("max_write_units")
    if mode == "PROVISIONED":
        for label, value in (("max_read_units", read_units), ("max_write_units", write_units)):
            if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                problems.append("PROVISIONED tables need a positive %s" % label)
        if isinstance(read_units, int) and read_units > MAX_READ_UNITS:
            problems.append("max_read_units %d is above the %d unit review threshold" % (read_units, MAX_READ_UNITS))
        if isinstance(write_units, int) and write_units > MAX_WRITE_UNITS:
            problems.append("max_write_units %d is above the %d unit review threshold" % (write_units, MAX_WRITE_UNITS))
    else:
        if any(isinstance(value, int) and value > 0 for value in (read_units, write_units)):
            problems.append("ON_DEMAND tables ignore provisioned units; remove max_read_units/max_write_units or switch to PROVISIONED")
    storage = doc.get("max_storage_in_gbs")
    if storage is not None and (not isinstance(storage, int) or isinstance(storage, bool) or storage <= 0):
        problems.append("max_storage_in_gbs must be a positive integer when set")
    return problems


def validate_lifecycle(doc):
    """Return problems with TTL and reclaim settings."""
    problems = []
    ttl = doc.get("ttl_days")
    retention_required = bool(doc.get("retention_required", False))
    if retention_required and ttl is None:
        problems.append("the table is marked retention_required but has no ttl_days, so rows never expire")
    if ttl is not None:
        if not isinstance(ttl, int) or isinstance(ttl, bool):
            problems.append("ttl_days must be an integer number of days")
        elif ttl < 1:
            problems.append("ttl_days below 1 expires rows faster than a daily job can read them")
        elif ttl > 3650:
            problems.append("ttl_days above 3650 is close to keeping rows forever; confirm that is intended")
    if doc.get("is_auto_reclaimable") is True and ttl is None:
        problems.append("auto reclaim is on but there is no ttl_days, so nothing becomes reclaimable")
    return problems


def validate_indexes(doc):
    """Return problems with the index list."""
    indexes = doc.get("indexes", [])
    if indexes is None:
        return []
    if not isinstance(indexes, list):
        return ["indexes must be a JSON array"]
    problems = []
    seen = set()
    for index in indexes:
        if not isinstance(index, dict):
            problems.append("every index must be a JSON object")
            continue
        name = index.get("name")
        if not isinstance(name, str) or not name.strip():
            problems.append("an index is missing its name")
            continue
        if name in seen:
            problems.append("index name %r is used twice" % name)
        seen.add(name)
        keys = index.get("keys")
        if not isinstance(keys, list) or not keys:
            problems.append("index %r needs at least one key" % name)
    if len(seen) > MAX_INDEXES:
        problems.append("%d indexes is above the review threshold of %d" % (len(seen), MAX_INDEXES))
    return problems


def audit_document(doc):
    """Audit a parsed table document and return a list of findings."""
    findings = []
    name = doc.get("name")
    if not isinstance(name, str) or not name.strip():
        findings.append("the table document has no name")
    findings.extend(validate_capacity(doc))
    findings.extend(validate_lifecycle(doc))
    findings.extend(validate_indexes(doc))
    return findings


def handle(raw):
    """Entry point: raw JSON text -> result dict."""
    try:
        doc = json.loads(raw)
    except (TypeError, ValueError):
        return {"ok": False, "error": "invalid JSON"}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "document must be a JSON object"}
    findings = audit_document(doc)
    return {"ok": True, "verdict": "pass" if not findings else "fail", "findings": findings}


if __name__ == "__main__":
    print(json.dumps(handle(sys.stdin.read()), indent=2, sort_keys=True))
