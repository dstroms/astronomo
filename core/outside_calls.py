"""A failed call to an outside service, kept as a named state that a person can retry.

Some steps of a mission need a service that is not ours: Gaia through VizieR for the comparison-star
magnitudes, JPL Horizons for an asteroid's position, Open-Meteo for the forecast.  When one of them cannot be
reached, the data is already on disk and the mission can still be finished later.  So that the mission does not
sit in limbo, the failure is recorded on the mission (``Mission.waiting_on``, so it survives a restart)
and shown by name ("waiting on Gaia DR3") instead of as a generic hold.

A record is a plain dict::

    {"service": "gaia", "label": "Gaia DR3 (via VizieR)", "purpose": "the comparison-star magnitudes",
     "step": "cross_reference", "observation_id": 7, "target": "SZ Lyn", "error": "...",
     "since": "2026-11-28T09:10:00+00:00", "last_attempt": "...", "attempts": 1}

Nothing here retries by itself and nothing here sends a file.  A person presses Retry (or runs
``python main.py --retry MISSION_ID``), see :mod:`core.retry_mission`.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

#: Service key -> how it is named to a person.
SERVICES = {
    "gaia": "Gaia DR3 (via VizieR)",
    "horizons": "JPL Horizons",
    "open_meteo": "the Open-Meteo forecast",
    "catalogue": "an outside catalogue",
}

#: Steps a person may retry.  Each one works from frames and data already on disk and never touches the mount.
RETRYABLE_STEPS = ("cross_reference", "check_weather")

_MAX_ERROR_CHARS = 300


def service_for_error(exc: BaseException) -> str:
    """Best guess at which service an exception came from, from its message."""
    text = str(exc).lower()
    if "gaia" in text or "vizier" in text:
        return "gaia"
    if "horizons" in text:
        return "horizons"
    if "open-meteo" in text or "open_meteo" in text or "forecast" in text:
        return "open_meteo"
    return "catalogue"


def _now_iso(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).replace(microsecond=0).isoformat()


def make_record(
    service: str,
    purpose: str,
    step: str,
    error: str | BaseException,
    *,
    observation_id: int | None = None,
    target: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """One failed outside call, first seen now."""
    when = _now_iso(now)
    return {
        "service": service,
        "label": SERVICES.get(service, service),
        "purpose": purpose,
        "step": step,
        "observation_id": observation_id,
        "target": target,
        "error": " ".join(str(error).split())[:_MAX_ERROR_CHARS],
        "since": when,
        "last_attempt": when,
        "attempts": 1,
    }


def _key(rec: dict[str, Any]) -> tuple[Any, ...]:
    return (rec.get("step"), rec.get("observation_id"), rec.get("service"))


def upsert(records: Iterable[dict[str, Any]] | None, new: dict[str, Any]) -> list[dict[str, Any]]:
    """Add ``new``; a failure of the same step, observation and service updates the old record instead.

    The old record keeps its ``since`` and counts the new failure in ``attempts``.
    """
    out: list[dict[str, Any]] = []
    merged = False
    for rec in records or []:
        if _key(rec) == _key(new):
            out.append({**new, "since": rec.get("since") or new["since"], "attempts": int(rec.get("attempts") or 1) + 1})
            merged = True
        else:
            out.append(dict(rec))
    if not merged:
        out.append(dict(new))
    return out


def resolve(
    records: Iterable[dict[str, Any]] | None, *, step: str, observation_id: int | None = None
) -> list[dict[str, Any]]:
    """The records left once the failure for ``step`` (and ``observation_id``, when given) has cleared."""
    return [
        dict(r) for r in records or []
        if not (r.get("step") == step and (observation_id is None or r.get("observation_id") == observation_id))
    ]


def is_retryable(rec: dict[str, Any]) -> bool:
    return rec.get("step") in RETRYABLE_STEPS


def headline(rec: dict[str, Any]) -> str:
    """``waiting on Gaia DR3 (via VizieR)``."""
    return f"waiting on {rec.get('label') or SERVICES.get(rec.get('service'), 'an outside service')}"


def sentence(rec: dict[str, Any]) -> str:
    """One sentence for a person: what failed, what it was for, and what to do."""
    who = rec.get("label") or SERVICES.get(rec.get("service"), "an outside service")
    what = f" for {rec['purpose']}" if rec.get("purpose") else ""
    where = f" ({rec['target']})" if rec.get("target") else ""
    tries = int(rec.get("attempts") or 1)
    again = f" It has failed {tries} times." if tries > 1 else ""
    reason = f" The last error: {rec['error']}" if rec.get("error") else ""
    if is_retryable(rec):
        todo = " The data is saved. Press Retry once the service is back; nothing is retried on its own."
    else:
        todo = ""
    return f"Waiting on {who}{what}{where}.{again}{reason}{todo}"


def summary_line(records: Iterable[dict[str, Any]] | None) -> str | None:
    """A short label for a list or a card: ``waiting on Gaia DR3 (via VizieR)`` or ``waiting on 2 outside services``."""
    active = list(records or [])
    if not active:
        return None
    names = []
    for rec in active:
        name = headline(rec)
        if name not in names:
            names.append(name)
    if len(names) == 1:
        return names[0]
    return f"waiting on {len(names)} outside services"
