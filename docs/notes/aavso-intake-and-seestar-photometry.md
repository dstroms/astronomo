# AAVSO intake and Seestar photometry: what is known (read 2026-11-28)

**Why this page exists:** [Phase 3.2](../../ROADMAP.md#phase-3-first-accepted-file) asks what the AAVSO wants to
receive, before we try to put a file through. This page records what has been read, who said it, and what is still
unanswered. Nothing here is an AAVSO statement unless it says so. Read it again before acting on any of it.

## Status of the question to the AAVSO

* **Asked:** a post in the community thread below, on the AAVSO forum (the thread has not been answered by AAVSO staff,
  and the post had not been approved when this was written).
* **Not yet asked:** a direct message to AAVSO staff (observer support or the technical contacts they publish).
* **No official answer yet** on the points in [Open questions](#open-questions-for-the-aavso).
* **A package to build from, not an acceptance.** On 2026-12-06 the preferred AAVSO package was set to
  [bandaid](https://github.com/mwcraig/bandaid) ([Phase 3.2](../../ROADMAP.md#phase-3-first-accepted-file)). Its README,
  read the same day, says it turns a folder of Seestar FITS into an AAVSO
  [starlist](https://github.com/AAVSO/public-utils/tree/main/schemas/starlist), that the copyright is AAVSO (2026) and
  the licence is MIT, and that it needs Python 3.12 or newer. That is a source for the tool. It is not a statement
  from AAVSO staff that this file is what they accept. No such statement has been found.

## Source 1: "Seestar and Photometry", AAVSO forum

<https://forums.aavso.org/t/seestar-and-photometry/5648/9> (read 2026-11-28). A community thread, not an AAVSO
statement. The author of the converter is the user `belphegorych`; the repository they point to is
`CosmoBehemothych/Seestar-AstroLab-AAVSO`. Dr. Bert Pablo and Dr. Brian Kloppenborg of the AAVSO are tagged in post 9;
no reply from either was visible when this was read.

### What people in the thread report (community-reported, not verified by us)

| Claim | Who | How much to trust it |
| ----- | --- | -------------------- |
| Seestar's own photometry CSV does not match the AAVSO's file format, so files must be converted before upload. | Thread author | Plausible, and consistent with how Astronomo writes its own file. |
| A Seestar-derived Extended Format file with `BAND=TG` can be uploaded through WebObs. The author uploaded one on 2026-11-16 and says they will delete it and resubmit. | Thread author | Shows the route is usable. Does **not** show the AAVSO endorses it, or that the data was accepted into the database as valid. |
| The firmware picks about 15 reference stars, fits one zero point per frame, and writes a summary CSV without the per-frame reference-star table. | Thread author | From their own inspection. Unverified. |
| In one W UMa run (2026-11-16, Seestar S30 Pro, IRCUT/TG), 14 of 15 firmware-chosen reference stars were saturated in raw frames, which shifted the summary magnitude about 0.39 mag bright (7.45 to 7.67 reported, against a catalogue maximum of 7.75) and inflated `MERR` to about 0.18. | Thread author | One run, one star. Worth treating as a failure mode to guard against, not as a measured rate. |
| Recalibrating from the per-frame CSVs, dropping saturated or outlier reference stars and refitting the zero point, gives 7.82 to 8.14, consistent with their own aperture photometry (7.96 to 8.02). | Thread author | Same caveat. The method is the author's, and the AAVSO has not been shown to accept it. |
| Occasional 0.35 to 0.40 mag shifts between Seestar `TG` and AAVSO `V` comparison values on real nights. | Thread author | Anecdotal. No study was done. |
| Firmware details (single frames, ensemble zero point with `max_mag = 11.5`, geocentric JD from NTP or the phone clock, Astrometry.net plate solves). | A string-level inspection of the firmware by the thread author | Unverified, and from reverse engineering. Check against [the firmware note](firmware-and-authentication.md) and the [hardware questions](../hardware-questions.md) before relying on it. |

### What other people suggested

* A pre-upload check that flags likely-saturated targets and warns when the comparison ensemble is thin. The thread
  author is adding warnings for saturation, fewer than 3 reference stars, and offsets above 0.40 mag against AAVSO values.

## Source 2: bandaid

<https://github.com/mwcraig/bandaid> (documentation read 2026-12-06; installed and run once the same day). The README
gives the copyright as AAVSO (2026) and the licence as MIT, and describes the tool as pre-alpha and "a temporary Smart
Telescope photometry solution". A browser version is at <https://mwcraig.github.io/browser-photom/>. Two things were not
read: the AAVSO `starlist` schema itself (the page returned no content), and the CLI and instrument reference pages
(they returned 404). Its API reference was read instead.

### What was read (from its documentation and `pyproject.toml`)

* It turns a folder of Seestar FITS frames into one `.star` file per frame (an AAVSO `StarListSet`), with a `StarList`
  for each of `TR`, `TG`, `TB` and `L4`, and writes a `qa_manifest.csv`.
* Each star carries `x`, `y`, `ra`, `dec`, `tot_count`, `count_err`, `bkgd_count` and `peak_count`. There are no
  magnitudes.
* Photometry is forced at Gaia catalogue positions, not at sources found in the image. It solves a coordinate system
  for every frame from a few stars, uses a neural centroiding model for bright stars, and fits a plane to place the
  faint ones.
* Its Seestar50 profile marks stars whose brightest pixel the firmware overwrote ("core-replaced", said to cost about
  0.3 mag) and drops them from every filter. That is the kind of failure Source 1 describes.
* It needs Python 3.12 or newer, pins a fork of one dependency and a schema package from git, and downloads its model
  weights from HuggingFace on first use. It also queries Gaia over the network.

### What was run (2026-12-06, simulated frames only)

The detail is in [the journal](../journal.md#2026-12-06-bandaid-tried-on-simulated-frames-desk-run-no-sky). In short: it
installs, it refuses our simulated header until told `--instrument Seestar50`, it then stops on the missing `CREATOR`
header key, and with test header values added it solves 0 of 22 simulated frames, as it should. No real Seestar frame
has been run.

### Header keys its Seestar50 profile reads, and what we write

The fuller table, with every key and every reader, is [the frame contract](../architecture.md#the-frame-contract).

| Read by bandaid | Written by our Alpaca writer |
| --- | --- |
| `DATE-OBS`, `EXPTIME`, `RA`, `DEC`, `OBJECT`, `TELESCOP` | Yes |
| `INSTRUME` (auto-detect needs "Seestar S50" in it) | Yes, but it holds the camera's name; whether it matches is unchecked on a real capture |
| `CREATOR`, `PROGRAM`, `BAYERPAT`, `SITELAT`, `SITELONG`, `STACKCNT`, `FILTER` | No |
| `AIRMASS` | No (the profile derives it when it is absent) |

Only `CREATOR` is confirmed to stop a run. The Alpaca writer writes `INSTRUME` and `TELESCOP` only when the telescope
reported a name, and says in the frame itself "No filter claimed". The simulated writer (`tools/mock_sky.py`) does
write `FILTER`, but not `CREATOR`, `PROGRAM`, `BAYERPAT`, `SITELAT`, `SITELONG` or `STACKCNT`, and writes
`INSTRUME = "Synthetic IMX462"`. A test that the writers carry exactly the keys it reads is in the
[Phase 3.2](../../ROADMAP.md#phase-3-first-accepted-file) plan.

### Three ways to use it (evaluated 2026-12-06, from documentation and our code, before the run)

1. **Run it as a second package.** The plugin calls the `bandaid` command in its own Python 3.12 environment and adds
   the output folder beside the Extended file. Smallest change, and our reduction is untouched.
2. **Use its counts for our magnitude.** Larger: our reduction, the findings table and the retry logic would read its
   output. It buys the saturation and core-replaced handling, and needs the Python 3.12 question settled.
3. **Write the `.star` format ourselves.** Not planned. We do not measure thousands of Gaia stars per frame, so the
   file would be much thinner than its own, and we would be re-deriving a tool the AAVSO maintains.

None of this is an AAVSO statement that it accepts a `.star` file, or wants per-frame counts instead of a person's
one-line report. See [Open questions](#open-questions-for-the-aavso), and add that one.

## What this means for Astronomo

These are observations about our own code, to be checked, not conclusions.

* **The fields we write match what the thread author uses:** `FILT=TG`, `TRANS=NO`, `MTYPE=STD`, `CNAME=ENSEMBLE`, and
  `CHART=Gaia DR3 G` (see `tools/upload_formats.py` and the variable-star plugin). Whether the AAVSO considers
  `CNAME=ENSEMBLE` with no `CMAG` acceptable for an ensemble that is not a VSP sequence is one of the open questions.
* **Saturated comparison stars.** The variable-star photometry clips outlying zero-point stars with two passes of
  2.5-sigma clipping, and the target list avoids targets bright enough to saturate. A search of the code did not
  find a check that rejects a saturated comparison star by pixel value. Check whether one is needed, because the
  failure above was caused by exactly that. This belongs with [Phase 4.1](../../ROADMAP.md#phase-4-claims-you-can-defend)
  and the known-answer tests, not with 3.2.
* **A thin ensemble.** Check what Astronomo does when few comparison stars survive clipping, and whether the file says so.
* **Our comparison stars come from Gaia, not from an AAVSO sequence.** This is [Phase 3.3](../../ROADMAP.md#phase-33-decide-on-the-aavsos-comparison-star-service)'s
  question, and the thread shows other tools meet the same one.

## Open questions for the AAVSO

None of these have an AAVSO answer yet. They are written so they can be sent as they are.

1. Is a Seestar `TG` submission with an ensemble comparison acceptable for the AAVSO International Database (AID), with
   suitable uncertainty and notes? Or is the on-board data treated as quick-look only, with raw-frame differential
   photometry against AAVSO comparison stars required for AID?
2. When there is no single comparison star, is `CNAME=ENSEMBLE`, `CMAG=na`, with the ensemble described in `NOTES`, the
   preferred Extended Format convention? What should `CHART` hold when the comparison stars are not from a VSP chart?
3. Are `TRANS=NO` and `MTYPE=STD` correct for untransformed `TG` data?
4. Is there a validator, a test intake, or an API that a new software tool should use, or is WebObs file upload the
   route for now? Is a different format or intake planned, and if so, when will it be published?
5. How does the AAVSO regard a tool that prepares files for a person to review and submit, with the person
   responsible for each upload?
6. Does the AAVSO want the per-frame `.star` files that [bandaid](#source-2-bandaid) writes (counts per Gaia star),
   instead of or beside an Extended report with a magnitude? Is bandaid the intended route for Seestar data, and is it
   stable, or "temporary" as its README says? What is the intake for `.star` files, if any?

## Next steps

* Wait for a reply in the thread, and decide when to ask staff directly.
* If an AAVSO source says a new intake or format is coming, record it above, with its date.
* Re-read the thread when it changes. It is a moving target.
* Run bandaid by hand on real Seestar frames and record the result in the journal (Phase 3.2, step 1). Until then, the
  Source 2 section is an account of documentation and of one run on simulated frames.
* Send question 6 above with the others when staff are asked directly.
