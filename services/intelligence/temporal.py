from __future__ import annotations

from datetime import date


BNS_EFFECTIVE_DATE = date(2024, 7, 1)


def assess_temporal_application(
    event_dates: list[date] | None, filing_date: date | None = None,
) -> dict:
    dates = sorted(set(event_dates or []))
    if not dates:
        return {
            "status": "QUALIFIED_REVIEW_REQUIRED", "applicability": "UNKNOWN",
            "reason": "alleged event date is unknown; filing date alone does not determine applicable substantive law",
            "effective_date": BNS_EFFECTIVE_DATE.isoformat(), "filing_date": filing_date.isoformat() if filing_date else None,
        }
    before = [item for item in dates if item < BNS_EFFECTIVE_DATE]
    after = [item for item in dates if item >= BNS_EFFECTIVE_DATE]
    if before and after:
        status, applicability, reason = (
            "QUALIFIED_REVIEW_REQUIRED", "TRANSITION_SPANNING",
            "alleged events span the IPC-to-BNS transition; each event requires separate temporal assessment",
        )
    elif before:
        status, applicability, reason = "CANDIDATE_FOR_REVIEW", "IPC_HISTORICAL", "all provided alleged event dates precede BNS commencement"
    else:
        status, applicability, reason = "CANDIDATE_FOR_REVIEW", "BNS_CURRENT_CANDIDATE", "all provided alleged event dates are on or after BNS commencement"
    return {
        "status": status, "applicability": applicability, "reason": reason,
        "event_dates": [item.isoformat() for item in dates], "effective_date": BNS_EFFECTIVE_DATE.isoformat(),
        "filing_date": filing_date.isoformat() if filing_date else None,
        "legal_determination": False,
    }

