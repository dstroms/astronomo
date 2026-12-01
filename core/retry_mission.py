"""Retry a step that waited on an outside service (a person presses Retry, or runs ``--retry MISSION_ID``).

When Gaia, VizieR, Horizons or the forecast could not be reached, the mission records which call failed
(:mod:`core.outside_calls`).  This module repeats only that step, from the frames and findings already saved:

* ``cross_reference``: the plugin's catalogue check runs again on the saved findings.  If the service now
  answers, the observation's result is replaced, and the anomaly screen, the upload files, the findings
  summary and the mission log are written again, in place, with the status the normal rules give them (for
  example a ``held`` file becomes a ``draft`` one).  The log says it was a retry.
* ``check_weather``: a mission asleep on a forecast it could not read is given a wake time of now, so the
  scheduler (``python main.py --schedule``) looks again.  A mission that is running looks again by itself.

What a retry never does: touch the telescope (it is given none, and any use of one raises), re-take frames,
send a file, or run by itself.  A retry that fails again keeps the waiting state and records the new error.
So does a bug in the plugin, and a failure while the files are being written: the old upload files stay until
the new ones are on disk.  A step that needs the mount is not in :data:`core.outside_calls.RETRYABLE_STEPS`,
so it is refused.
"""

from __future__ import annotations

import logging
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from config import Settings
from core import graph, outside_calls
from core import submission as submission_files
from core.lease import Lease, LeaseError, liveness
from db.database import Database
from tools.catalogs import CatalogClient
from tools.weather import WeatherClient
from writer import LogWriter

log = logging.getLogger(__name__)


class NoTelescope:
    """Stands in for the telescope during a retry.  Any use of it is a bug, and raises."""

    mock = True
    connected = False

    def __getattr__(self, name: str) -> Any:
        raise RuntimeError(f"a retry must never touch the telescope (tried to use .{name})")


@dataclass
class RetryResult:
    """What a retry did, for the command line and the dashboard."""

    ok: bool  # at least one waiting step was finished, or there was nothing to do
    messages: list[str] = field(default_factory=list)
    finished: int = 0  # steps that now have their result
    still_waiting: int = 0  # steps that failed again
    rebuilt: bool = False  # the upload files and the log were written again

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok, "messages": list(self.messages), "finished": self.finished,
            "still_waiting": self.still_waiting, "rebuilt": self.rebuilt,
        }


def _refuse(message: str) -> RetryResult:
    return RetryResult(ok=False, messages=[message])


def _night_from_log(db: Database, mission_id: str) -> str | None:
    """The date in the name of the mission log (missions written before the night was saved)."""
    for art in db.list_artifacts(mission_id, "mission_log"):
        match = re.search(r"(\d{4}-\d{2}-\d{2})", Path(str(art.get("path") or "")).name)
        if match:
            return match.group(1)
    return None


def _file_names(records: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for rec in records:
        for name in [rec.get("file"), *(rec.get("attachments") or [])]:
            if name:
                names.append(Path(str(name)).name)
    return names


def _remove_stale_files(old: list[dict[str, Any]], new: list[dict[str, Any]], results_dir: Path) -> None:
    """Delete upload files the earlier run wrote that the new run did not.

    Called only after the new files are on disk, so a file that changed status does not leave its old name
    behind, and a rewrite that fails does not take the old file with it.  Only names from the earlier
    manifest, inside the results folder, are removed.
    """
    root = results_dir.resolve()
    keep = set(_file_names(new))
    for name in _file_names(old):
        if name in keep:
            continue
        path = (results_dir / name).resolve()
        if path.parent == root and path.is_file():
            path.unlink()


def retry_mission(
    settings: Settings, mission_id: str, *, plugin: Any | None = None,
    plugin_loader: Callable[[str, Settings], Any] | None = None, catalogs: CatalogClient | None = None,
    weather: WeatherClient | None = None,
) -> RetryResult:
    """Repeat the steps ``mission_id`` is waiting on.  Never touches the telescope; never sends a file.

    ``plugin`` is the mission's plugin, or ``plugin_loader(name, settings)`` builds it (``plugins.load_plugin``;
    ``core`` does not import the plugins itself).
    """
    from langgraph.checkpoint.sqlite import SqliteSaver

    db = Database(settings.db_path)
    conn: sqlite3.Connection | None = None
    try:
        mission = db.get_mission(mission_id)
        if mission is None:
            return _refuse(f"there is no mission {mission_id} in {settings.db_path}")
        waiting = list(mission.get("waiting_on") or [])
        if not waiting:
            return RetryResult(ok=True, messages=[f"mission {mission_id} is not waiting on anything"])
        refused = [w for w in waiting if not outside_calls.is_retryable(w)]
        if refused and len(refused) == len(waiting):
            return _refuse(
                "the step it waits on needs the telescope (" + ", ".join(sorted({str(w.get('step')) for w in refused}))
                + "); a retry never touches the mount"
            )
        state_label = liveness(mission, settings.lease_timeout_s)
        if state_label == "running":
            return _refuse(f"mission {mission_id} is still running; it can be retried after it finishes")

        result = RetryResult(ok=True)
        weather_waits = [w for w in waiting if w.get("step") == "check_weather"]
        xref_waits = [w for w in waiting if w.get("step") == "cross_reference"]

        if weather_waits:
            _retry_weather(db, mission, result)
        if xref_waits:
            if plugin is None:
                if plugin_loader is None:
                    return _refuse("no plugin was given to retry with")
                try:
                    plugin = plugin_loader(mission.get("plugin_name") or settings.active_plugin, settings)
                except Exception as exc:  # noqa: BLE001 - a plugin that will not load is reported, not raised
                    return _refuse(str(exc))
            runtime = graph.AstronomoRuntime(
                settings=settings, plugin=plugin, telescope=NoTelescope(),  # type: ignore[arg-type]
                weather=weather or WeatherClient(settings), catalogs=catalogs or CatalogClient(settings),
                writer=LogWriter(settings), db=db, sleep_fn=lambda _s: None,
            )
            conn = sqlite3.connect(settings.checkpoint_path, check_same_thread=False)
            app = graph.build_graph(runtime, SqliteSaver(conn))
            state = dict(app.get_state(graph.mission_config(mission_id)).values or {})
            if not state:
                return _refuse(
                    f"mission {mission_id} has no saved state to rebuild its files from; the frames are on disk, "
                    f"so `python main.py --reanalyze {mission_id}` still works"
                )
            try:
                with Lease(db, mission_id, settings.lease_timeout_s):
                    _retry_cross_references(runtime, mission, state, xref_waits, result)
            except LeaseError as exc:
                return _refuse(str(exc))
        result.ok = result.still_waiting == 0 or result.finished > 0
        return result
    finally:
        if conn is not None:
            conn.close()
        db.dispose()


def _retry_weather(db: Database, mission: dict[str, Any], result: RetryResult) -> None:
    mission_id = mission["id"]
    if mission.get("status") == "SLEEP" and not mission.get("stop_requested"):
        db.update_mission(mission_id, wake_at=datetime.now(timezone.utc))
        msg = ("Retried the weather wait: the mission will look at the forecast again the next time it is resumed. "
               "Run `python main.py --schedule` to resume it.")
        db.add_log(mission_id, msg, node="check_weather", kind="retry")
        result.messages.append(msg)
    else:
        result.messages.append(
            f"mission {mission_id} is {mission.get('status')}, not asleep on the forecast; it checks again by itself when it runs"
        )


def _retry_cross_references(
    rt: graph.AstronomoRuntime, mission: dict[str, Any], state: dict[str, Any], waits: list[dict[str, Any]],
    result: RetryResult,
) -> None:
    mission_id = mission["id"]
    observations = [dict(o) for o in state.get("observations") or []]
    by_id = {o.get("observation_id"): o for o in observations}
    errors = list(state.get("errors") or [])
    finished: list[tuple[Any, str]] = []
    for wait in waits:
        rec = by_id.get(wait.get("observation_id"))
        if rec is None:
            msg = f"observation {wait.get('observation_id')} is not in the saved state, so it cannot be retried"
            result.messages.append(msg)
            result.still_waiting += 1
            continue
        target = rec["target"]
        xref, failures, error = graph.run_cross_reference(rt, rec["findings"], target)
        # An empty failure list clears the wait.  A plugin bug is not an outside failure, so leave the wait
        # where it is: the old result and the Retry button both stay.
        if failures:
            graph.record_outside_calls(
                rt, mission_id, "cross_reference", wait.get("observation_id"), target["name"], failures
            )
            names = ", ".join(sorted({outside_calls.SERVICES.get(f["service"], f["service"]) for f in failures}))
            msg = f"Retried the catalogue check for {target['name']}: still waiting on {names} ({failures[0]['error'][:160]})."
            rt.db.add_log(mission_id, msg, node="cross_reference", level="WARNING", kind="retry")
            result.messages.append(msg)
            result.still_waiting += 1
            continue
        if error is not None:
            msg = f"Retried the catalogue check for {target['name']}, but it failed: {error}"
            rt.db.add_log(mission_id, msg, node="cross_reference", level="ERROR", kind="retry")
            result.messages.append(msg)
            result.still_waiting += 1
            continue
        rec["crossref"] = xref
        rt.db.update_observation(wait["observation_id"], crossref=xref)
        finished.append((wait.get("observation_id"), target["name"]))
        msg = f"Retried the catalogue check for {target['name']}: it worked. {xref.get('summary', '')}".strip()
        rt.db.add_log(mission_id, msg, node="cross_reference", kind="retry")
        result.messages.append(msg)
        result.finished += 1
    if not finished:
        return

    state = {**state, "observations": observations}
    night = state.get("night") or _night_from_log(rt.db, mission_id)
    if night:
        state["night"] = night
    finished_names = [name for _obs, name in finished]
    state["errors"] = [e for e in errors if not any(e.startswith(f"cross_reference({n})") for n in finished_names)]
    results_dir = Path(state.get("results_dir") or (rt.settings.missions_dir / mission_id / "results"))
    old_submissions = list(state.get("submissions") or [])
    # The same three steps the graph ends with, on the saved state.  The mission's own status is not changed.
    # The wait stays until the new files and the log exist.  The old files stay until then too.
    waiting_before_clear: list[dict] = []
    cleared = False
    try:
        screened = graph.screen_anomalies(rt, state)
        state.update({k: screened[k] for k in ("anomalies", "below_threshold") if k in screened})
        packaged = graph.package_submission(rt, state)
        state.update({k: packaged[k] for k in ("submissions", "results_dir") if k in packaged})
        waiting_before_clear = list((rt.db.get_mission(mission_id) or {}).get("waiting_on") or [])
        for observation_id, target_name in finished:
            graph.record_outside_calls(rt, mission_id, "cross_reference", observation_id, target_name, [])
        cleared = True
        graph.write_log(rt, state)
    except Exception as exc:  # noqa: BLE001 - a failed rewrite must leave the mission waiting, not finished
        if cleared:
            rt.db.update_mission(mission_id, waiting_on=waiting_before_clear or None)
        log.exception("Retry of %s could not rewrite its files", mission_id)
        result.still_waiting += len(finished)
        result.finished -= len(finished)
        msg = f"The catalogue check worked, but the files could not be written again: {exc}"
        rt.db.add_log(mission_id, msg, node="cross_reference", level="ERROR", kind="retry")
        result.messages.append(msg)
        return
    _remove_stale_files(old_submissions, list(state.get("submissions") or []), results_dir)
    result.rebuilt = True
    result.messages.append(
        "The upload files, the findings summary and the mission log were written again. "
        + submission_files_summary(state.get("submissions") or [])
    )
    log.info("Retry of %s finished: %s", mission_id, result.messages[-1])


def submission_files_summary(records: list[dict[str, Any]]) -> str:
    counts = submission_files.summarize(records)
    parts = [f"{n} {status.replace('_', ' ')}" for status, n in counts.items() if n]
    return ("Upload files: " + ", ".join(parts) + ". Nothing was sent.") if parts else "No upload files were produced."
