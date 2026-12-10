# Architecture and layout

How the code is organised, how a mission runs, what a mission produces (upload files, a findings summary and a mission log, in one folder) and what is stored. The README has a smaller diagram of the overall shape ([How it fits together](../README.md#how-it-fits-together)).

## The overall shape

```mermaid
flowchart LR
    person(["Operator"])

    subgraph ui["Interfaces"]
        cli["main.py<br/>run, resume, schedule"]
        api["Dashboard API and React UI<br/>reads the database, never talks to the telescope"]
    end

    subgraph core["core/ : knows no science case"]
        run["LangGraph mission graph<br/>checkpointed, resumes after a crash"]
        rules["Rules kept in code<br/>weather and site interlocks, anomaly threshold, upload-file statuses"]
        firewall["digest.py, the data firewall<br/>a model may see only a short digest"]
    end

    subgraph plugin["Plugin boundary: BaseExperimentPlugin"]
        hooks["variable_stars, transit_finder, asteroid_finder, rubin_followup, yours<br/>targets, exposure plan, reduction, cross-reference, anomalies, upload files"]
    end

    subgraph tools["tools/"]
        scope["Seestar controller<br/>real (Alpaca or JSON-RPC) or mock"]
        wx["Open-Meteo weather"]
        cat["Catalogues: Gaia, Horizons"]
    end

    llm["Optional language model<br/>off by default"]
    db[("SQLite<br/>telemetry and checkpoints")]
    out["Upload files and a Markdown mission log"]

    person --> cli
    person --> api
    api -. "a confirmed start runs main.py --from-plan" .-> cli
    cli --> run
    api --> db
    run --- rules
    run <--> hooks
    run --> scope
    run --> wx
    run --> cat
    run --> db
    run --> out
    out -- "a person reviews and sends" --> person
    run -- "short digest" --> firewall
    firewall --> llm
    llm -- "observing rationale only" --> run
```

- **The plugin boundary.** `core/` and `tools/` know no science case. A plugin supplies targets, an exposure plan, the reduction, the cross-check, the anomaly proposals and the upload files; core runs the mission and decides the statuses. Adding a science case does not touch core ([Writing a plugin](writing-a-plugin.md)).
- **Rules stay in code.** Weather gating, site interlocks, parking, the anomaly threshold and which upload files can be marked ready are plain Python. A plugin or a model cannot lower them.
- **The data firewall.** A model never receives raw data, FITS paths, tables or findings. It sees a short digest of scalar fields, and `core/digest.py` rejects anything larger or array-like before it is sent.
- **The model's role.** Optional and advisory. Today it writes one thing, the observing rationale shown on the dashboard. Nothing it writes gates weather, hardware, detections or the files ([Language models](models.md#language-models-optional)).
- **Nothing is sent.** Astronomo writes files; a person reads each one and submits it from their own account.

## How a mission runs

The diagram below is the mission. A node that has its own page is linked from the table. The telescope step is labeled **The visit**, the same label as [Telescope control during a visit](architecture/telescope-control.md). In the code that step is `execute_observation`.

```mermaid
flowchart TD
    start(["START"]) --> hyp["generate_hypothesis"]
    hyp -- "target has a start time" --> wait["wait_for_visit"]
    hyp --> wx{"check_weather"}
    wait --> wx
    wx -- "clear" --> obs["The visit<br/>execute_observation"]
    wx -- "cloudy or unsafe" --> sl["sleep"]
    sl -- "re-check" --> wx
    sl -- "never clears" --> rel["release"]
    rel -. "resumes at the wake time" .-> wx
    obs --> red["reduce_data"] --> xr["cross_reference"]
    xr -- "more targets" --> wx
    xr -- "none left" --> scr["screen_anomalies"] --> pkg["package_submission"] --> log["write_log"] --> done(["END"])
```

| Node                  | What it does                                                                                                                                                                     |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `generate_hypothesis` | `plugin.generate_targets()` → validate, rank by priority, cap at `MAX_TARGETS`. Each target says which network chose it and why (`network.sources`, `task`, `reason`, `score`).  |
| `wait_for_visit`      | Only for a target that has a start time (a scheduled visit, or a survey replay): blocks on the mission clock until it is due (status `WAITING`). |
| `check_weather`       | Open-Meteo. **Cloud cover > 30 %** (or wind, precipitation, missing data, or — on real hardware — Sun above −12°) → status `SLEEP`.                                              |
| `sleep`               | Wait, re-check; after `MAX_SLEEP_CYCLES` the mission is `ABORTED` (and still screens, packages and logs whatever it already has).                                                |
| `release`             | If the weather never clears, the mission keeps a wake time and hands the process back instead of aborting; the scheduler resumes it. |
| `execute_observation` | `plugin.get_exposure_plan()` + `SeestarController.capture_sequence()` → FITS files. The Alpaca visit is drawn in [Telescope control during a visit](architecture/telescope-control.md). |
| `reduce_data`         | `plugin.analyze_frames(fits_paths)` → structured findings.                                                                                                                       |
| `cross_reference`     | `plugin.cross_reference(findings, catalogs, target)`; catalog outages are recorded, not fatal.                                                                                   |
| `screen_anomalies`    | `plugin.detect_anomalies()` proposes leads with a significance in sigma; **core** keeps only those at or above `ANOMALY_MIN_SIGMA`, so a plugin cannot talk itself into raising an alarm. |
| `package_submission`  | `plugin.build_submissions()` → upload files + `manifest.json` in `results/`. A draft with missing information is held back or marked `DRAFT_`; nothing is sent.                |
| `write_log`           | Writes the **mission log** and the **findings summary** as Markdown into `results/` (no model-written text), including any anomaly flagged for a person to review.               |

Archive missions skip `check_weather` (a survey's conditions are part of its data) and wait on the replay clock instead. See
[Real data and long cadences](real-data.md).

**Failure policy:** an exception in any node marks the mission `FAILED` (message stored, mission stops), except a
transient network or link error, which is retried a few times with backoff first (`ASTRONOMO_NODE_RETRIES`). A device
error is never retried. Telescope errors park the mount. Weather outages fail *safe* (sleep).

## Layout

```
config.py              env-driven Settings (ASTRONOMO_* variables), active plugin, MOCK_MODE
main.py                CLI: loads the active plugin dynamically, runs/resumes missions
core/
  base_plugin.py       BaseExperimentPlugin ABC + contract validation
  state.py             MissionState (TypedDict), status enum, JSON sanitiser
  graph.py             LangGraph state machine, SQLite checkpointing, telemetry mirroring
  llm.py               model-agnostic client: Ollama / OpenAI-compatible / Anthropic, budgets, cache, ledger
  digest.py            the data firewall: only concise JSON digests may reach a model
  clock.py             mission clocks: wall time, or a replay clock (survey time at N x speed, or jumping)
  archive.py           ArchiveSource contract (frames from a public survey) + a retrying HTTP helper
  lease.py             ownership lease + heartbeat, so several processes can run missions side by side
  networks.py          Pro-Am target lists: cached/stale-tolerant fetch, name matching, the target `network` block and its validation
  site.py              the observing site: where it comes from (environment, `site.json`, placeholder), its horizon, and a place search
  interlocks.py        site interlocks: observing window, altitude, Sun and Moon separation, as pure rules the graph and the Opportunities page share
  pointing.py          where the telescope will point across a window (altitude, azimuth, compass, crosses the saved horizon): a prediction for a plan or a mission overview, pure sums, never moves the mount
  planning.py          the hand-off from a planned observation to a mission (`main.py --from-plan`): re-check a plan, settle it when the mission ends
  opportunities.py     the shape (and validator) of an opportunity report: what a person could take part in, with reachable/blocked reasons and an impact estimate
  submission.py        SubmissionDraft + writing upload files: status, SIMULATED_/REPLAY_/DRAFT_ prefixes, manifest.json (never sends)
  anomaly.py           the anomaly screen (threshold enforced here, not by plugins) and the flags for a person to review
  mission_log.py       the automated mission log (a document spec built only from the mission record; no model text)
  findings.py          the findings summary: the plugin's measured value, quoted error and caveats, plus the checks before sending
plugins/
  __init__.py          registry: load_plugin(name) -> instance (no core imports a concrete plugin)
  asteroid_finder/     example plugin: plugin.py = interface (and ADES drafts), reduction.py = detection,
                       mpc.py = the MPC NEO Confirmation Page as a target list,
                       scene.py = its simulated sky (the mover) and offline ephemeris stand-in,
                       ztf.py = real Zwicky Transient Facility images via NASA/IPAC IRSA (archive mode)
  transit_finder/      example plugin: plugin.py = interface, photometry.py = light curve + fit,
                       scene.py = simulated host star + night systematics, transit_model.py,
                       archive.py = NASA Exoplanet Archive client (incl. the TTV flag),
                       networks.py = ExoClock + Exoplanet Watch parsing, merge and staleness ranking,
                       opportunities.py = which listed planets this site can reach in the next 30 days, and what a timing is worth
  rubin_followup/      example plugin: plugin.py = interface, fink.py = Fink (Rubin alert broker) client,
                       photometry.py = stack, Gaia zero point, forced photometry, scene.py = simulated transient
  variable_stars/      AAVSO variable-star visits: plugin.py = interface and the Extended draft,
                       photometry.py = one magnitude from the transit reduction, scene.py = simulated eclipse,
                       networks.py = the AAVSO Target Tool list, opportunities.py = which listed stars this site
                       can reach, dashboard.py = the light curve
tools/
  weather.py           Open-Meteo wrapper (cloud, wind, precip, seeing *proxy*), fails safe
  telescope.py         SeestarController: real JSON-RPC over TCP, or mock FITS generator
  catalogs.py          astroquery Horizons; Gaia DR3 cone search (Harvard VizieR mirror, then the ESA archive; kept on disk)
  astrometry.py        WCS helpers, translation estimator, sun/target altitude (also vectorised), UTC <-> BJD_TDB
  upload_formats.py    pure writers for AAVSO Exoplanet, AAVSO Extended and MPC ADES files (they refuse what the spec forbids)
  imaging.py           background subtraction, star detection, frame times, green-channel extraction (shared by plugins)
  mock_sky.py          generic synthetic sky (stars, noise, WCS) + the SkyScene hook plugins fill in
writer/
  markdown_writer.py   renders the mission log's document spec as a Markdown file plus a figures/ folder
  findings_writer.py   renders the findings spec as a Markdown page with the finder image
db/                    SQLAlchemy models (Mission, Target, Observation, Artifact, PlannedObservation, + telemetry) & repo
dashboard/api/         versioned HTTP API (`/api/v1`) and the bundled React UI from `frontend/dist`; does not talk to the telescope
dashboard/first_frame.py  first-frame picture and setup-check copy (reads missions/<id>/first_frame.png)
dashboard/frames.py    the first-frame view and every later FITS frame, stretched for a person to look at
dashboard/plans.py     plan helpers; Rehearse and a confirmed Start run `main.py --from-plan` (does not talk to the telescope)
dashboard/opportunities.py  reachable targets, windows, impact estimates, planning (reads the cached network lists; starts nothing)
dashboard/fleet.py     mission rows: lifecycle, liveness, visit/frame progress, wake-up times
dashboard/vocab.py     plain-language vs technical wording, state colours, lifecycle lanes, glossary
dashboard/plugin_ui.py plugin views: `summarise` (plain-language outcome), `evidence` (JSON for any frontend)
frontend/              React client of `/api/v1` (sources here; `dist/` is shipped so a checkout has a UI)
                       `cd frontend && npm test` mounts each route in jsdom (Node 18+; not part of pytest)
tests/                 pytest suite (Python only; serving `frontend/dist` is checked, JS is not executed)
```

**The rule:** `tools/` and `core/` know no science case. Anything that mentions a mover, a transit or any
other experiment -- its simulated objects, its offline stand-ins, its domain models and clients -- lives in that
plugin's package. `tests/test_scene.py` enforces it (shared tools may not mention a science case or import a plugin).

## Headless pipeline, bundled UI

`core/` and `main.py` run missions with no UI. Telemetry is SQLite (WAL). A browser is never required.

`python -m dashboard.api` is the bundled way to watch and to plan: it is the `/api/v1` contract and it
serves the React UI from `frontend/dist` (shipped, so a checkout does not need Node). A confirmed start
runs `python main.py --from-plan`. Nothing in `dashboard/` talks to the telescope. The contract is
[docs/api.md](api.md).

`frontend/` is the source of that React client. It lives in this repository for now; it may move to its
own repo. If `frontend/dist` is missing, `python -m dashboard.api` is still the API.

## The frame contract

The frames on disk are the interface between capture and science. Whatever writes them (the real telescope over Alpaca, the
simulator, an archive adapter) and whatever reads them (the reduction here, [bandaid](https://github.com/mwcraig/bandaid), a person's own tool)
meet at the FITS header. *Drafted 2026-12-06 from the code and from the first bandaid run; no test enforces it yet. A test that
the writers carry the keys readers need is planned in [Phase 3.2](../ROADMAP.md#phase-32-find-out-what-the-aavso-wants-then-meet-it).*

| Key | Alpaca writer (`tools/seestar_alpaca.py`) | Simulator (`tools/mock_sky.py`) | Read by Astronomo | Read by bandaid's Seestar50 profile |
| --- | --- | --- | --- | --- |
| `DATE-OBS` | UTC exposure start; `TIMESRC` says where it came from (unconfirmed accuracy) | yes | yes (spacing is assumed if absent) | yes |
| `EXPTIME` | yes | yes | yes (`EXPOSURE` as a fallback, 10 s if neither) | yes |
| `RA`, `DEC` | the **target's** position, not where the telescope pointed | yes | yes: the start of the plate solve | yes: it selects the Gaia stars to solve against (a pool within 0.67 degrees of this pointing, in the 2026-12-06 run) |
| `OBJECT` | yes | yes | yes | yes |
| `PIXSCALE` | the nominal scale for the frame size | yes | yes (nominal if absent) | its own profile fixes 2.376 arcsec/pixel and rejects a solve more than 0.5% off |
| `INSTRUME` | the camera's name, when the telescope reports one | `Synthetic IMX462` | the transit plugin's 2x2 averaging applies only if it contains "seestar" and `BAYERPAT` is absent | auto-detection needs "Seestar S50" in it |
| `TELESCOP` | the telescope's name, when reported | `Seestar S50 (MOCK)` | no | yes |
| `BAYERPAT` | not written (unconfirmed, [row 19](hardware-questions.md)) | not written | yes, if present | yes |
| `CREATOR`, `PROGRAM`, `SITELAT`, `SITELONG`, `STACKCNT` | not written | not written | no | yes (`CREATOR` is confirmed required; the rest are not yet known to be) |
| `FILTER` | not written ("No filter claimed") | yes | no | yes |
| `TARGRA`, `TARGDEC` | added by the setup check to the frame it solves; `RA` and `DEC` are left as commanded | n/a | yes: where the target is on the chip | no |
| Sky coordinates (`CTYPE`, `CRVAL`, `CD`) | not written by the capture; the setup check adds a local plate solution to the frame it solves | yes | yes, where present | solves its own, for every frame |

What this shows, and the risks to check on a real run:

- **`INSTRUME` serves two readers with different needs.** What a real Seestar's Alpaca camera reports has not been recorded here.
  Both our averaging rule and bandaid's auto-detection depend on it containing "seestar".
- **`RA` and `DEC` are the target, not the frame centre.** Before a pointing correction the target was 56 to 161 arcmin off the
  chip on 2026-11-18, and after one it was about 5 to 15 arcmin from the centre ([journal](journal.md)). A reader that treats the
  header as the pointing, as bandaid does, may select the wrong stars for frames that started off target.
- **`BAYERPAT` is unconfirmed.** Write it only from a real Seestar-app file, never from a guess.
- **Adding a key is safe for existing readers; changing one is not.** Changing what `RA` or `DATE-OBS` hold would need every
  reader checked.

## What a mission produces

A mission ends with one folder a person opens, `missions/<id>/results/` (the frames stay beside it in `frames/`):

- The upload files and `manifest.json`. Core, not the plugin, decides each file's status:
  `simulated`, `replay`, `draft` (a blocker is listed), `ready_for_review` or `held` (no file written). Simulated and replayed
  data can never be `ready_for_review`, file names carry `SIMULATED_`/`REPLAY_`/`DRAFT_`, and `sent` is always `false`.
- `findings_<night>.md`: the findings summary. What each observation measured, the error that was quoted for it, how it compares with
  what is already published, the first frame as a finder image, what the plugin's numbers do and do not mean, and a list of what a
  person must check before sending. The numbers and the caveats are the plugin's words (`result_notes` and `caveats`); core adds the
  checks that hold for every mission. It contains no model-written text.
- `mission_log_<night>.md`: the mission log, always, as Markdown with a `figures/` folder beside it. It lists each target with
  its network, task and reason, what each observation found, the files and their blockers, and the anomaly screen's result
  (including what fell below the threshold, as leads for a person to check). It contains no model-written text, and carries the
  credit line for any replayed public data set.

Missions run before 2026-11-21 keep the old layout (`submissions/` and `log/`); the dashboard finds their files through the database.

An anomaly is a flag in the mission log.

A plugin proposes anomalies and drafts; **core enforces the bar and the statuses**, so a plugin cannot raise an alarm below the
threshold or mark a simulated file as ready. A failing `detect_anomalies` or `build_submissions` costs the mission only that output
(the error is recorded and the rest continues).

## The mission log writer

`core/mission_log.py` builds a *document spec* (title, sections, tables, figures) from the mission record, and
`writer/markdown_writer.py` renders it. The writer adds two generic sections: the observing log (the weather at the start of each
observation) and a reproducibility table (mission ID, plugin, language model use, Python and package versions). Table cells are
escaped so a pipe or a line break in a value cannot break a table. Simulated runs carry a **Simulation** banner. It is plain
Markdown on purpose: it diffs, searches and copies cleanly, a person can edit it before sharing it, and the dashboard serves the
same file as a download.

## Telemetry

Everything the dashboard shows is in SQLite (WAL mode, safe to read while a mission writes), except the live first-frame view: that PNG is written into the mission folder the moment the frame is on disk, and a UI reads the file so the operator sees it before the next exposure. The rest is in SQLite:
missions, targets, observations, artifacts (one row per upload file, per findings summary and per mission log), weather readings, and a `log_events` stream containing node
start/end/error markers plus all Astronomo log lines emitted while a node runs. `planned_observations` holds the notes a person made on the
Opportunities page (a target, its window, why, and the estimate shown at the time) and follow a life cycle: `PLANNED`, then `STARTED` (linked to
the mission built from it with `main.py --from-plan`, from the terminal or from a confirmed button on the Plans page), then `DONE` or `MISSED` (or back to `PLANNED`, with the reason, if the mission stopped in setup before keeping data and the window is still open); or `CANCELLED`. The Plans page lists every plan. `main.py --schedule` lists due plans and resumes a weather wait. It starts a plan only with `--confirm`. Self-start stays off until the mount has been confirmed.
