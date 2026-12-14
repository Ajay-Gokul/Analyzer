"""Deterministic parsing and analysis for application logs."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from typing import Any

SEVERITIES = ("INFO", "WARN", "ERROR", "FATAL")
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"
TEXT_LOG_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+"
    r"(?P<severity>INFO|WARN|ERROR|FATAL)\s+(?P<message>.*)$",
    re.IGNORECASE,
)


def parse_log_content(content: str, file_name: str = "") -> tuple[list[dict[str, Any]], list[str]]:
    """Parse text logs or JSON records while retaining malformed input."""
    if file_name.lower().endswith(".json"):
        return _parse_json_content(content)
    return _parse_text_content(content)


def analyze_log_entries(entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Return deterministic counts, recurring errors, and basic anomalies."""
    severity_counts = Counter(entry["severity"] for entry in entries)
    error_entries = [entry for entry in entries if entry["severity"] in {"ERROR", "FATAL"}]
    warning_entries = [entry for entry in entries if entry["severity"] == "WARN"]
    error_groups = Counter(_normalize_message(entry["message"]) for entry in error_entries)

    return {
        "total_entries": len(entries),
        "severity_counts": {severity: severity_counts.get(severity, 0) for severity in SEVERITIES},
        "total_errors": len(error_entries),
        "total_warnings": len(warning_entries),
        "parse_error_count": sum(1 for entry in entries if entry.get("parse_error")),
        "recurring_errors": [
            {"pattern": pattern, "count": count}
            for pattern, count in error_groups.most_common()
        ],
        "affected_services": _top_values(entries, "service"),
        "affected_endpoints": _top_values(entries, "endpoint"),
        "unusual_patterns": _detect_unusual_patterns(entries, error_entries),
    }


def _parse_text_content(content: str) -> tuple[list[dict[str, Any]], list[str]]:
    entries: list[dict[str, Any]] = []
    parse_errors: list[str] = []

    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        match = TEXT_LOG_PATTERN.match(line)
        if match:
            entries.append(
                {
                    "timestamp": match.group("timestamp"),
                    "severity": match.group("severity").upper(),
                    "message": match.group("message").strip(),
                    "raw": raw_line,
                }
            )
            continue

        parse_errors.append(f"Line {line_number} does not match the supported text format")
        entries.append(
            {
                "timestamp": None,
                "severity": "UNKNOWN",
                "message": line,
                "raw": raw_line,
                "parse_error": True,
            }
        )

    return entries, parse_errors


def _parse_json_content(content: str) -> tuple[list[dict[str, Any]], list[str]]:
    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        return [], [f"Invalid JSON: {exc.msg}"]

    records = payload if isinstance(payload, list) else [payload]
    entries: list[dict[str, Any]] = []
    parse_errors: list[str] = []
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            parse_errors.append(f"JSON record {index} is not an object")
            continue
        severity = str(record.get("severity", record.get("level", "UNKNOWN"))).upper()
        if severity not in SEVERITIES:
            parse_errors.append(f"JSON record {index} has unsupported severity")
        entries.append(
            {
                "timestamp": _string_or_none(record.get("timestamp")),
                "severity": severity,
                "message": str(record.get("message", "")),
                "service": _string_or_none(record.get("service")),
                "endpoint": _string_or_none(record.get("endpoint")),
                "raw": record,
                **({"parse_error": True} if severity not in SEVERITIES else {}),
            }
        )
    return entries, parse_errors


def _normalize_message(message: str) -> str:
    normalized = message.lower()
    normalized = re.sub(r"\b\d+(?:\.\d+)?\b", "<number>", normalized)
    normalized = re.sub(r"\b[0-9a-f]{8}-[0-9a-f-]{27,}\b", "<id>", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def _top_values(entries: list[dict[str, Any]], field: str) -> list[dict[str, Any]]:
    values = Counter(entry[field] for entry in entries if entry.get(field))
    return [{"value": value, "count": count} for value, count in values.most_common()]


def _detect_unusual_patterns(
    entries: list[dict[str, Any]], error_entries: list[dict[str, Any]]
) -> list[str]:
    patterns: list[str] = []
    if entries and len(error_entries) / len(entries) >= 0.5:
        patterns.append("Errors or fatal entries make up at least half of all parsed entries")

    timestamps = []
    for entry in error_entries:
        try:
            timestamps.append(datetime.strptime(entry["timestamp"], TIMESTAMP_FORMAT))
        except (TypeError, ValueError):
            continue
    if len(timestamps) >= 3 and (max(timestamps) - min(timestamps)).total_seconds() <= 300:
        patterns.append("At least three errors occurred within a five-minute interval")
    return patterns


def _string_or_none(value: Any) -> str | None:
    return str(value) if value is not None else None
