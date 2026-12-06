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

## Next steps

* Wait for a reply in the thread, and decide when to ask staff directly.
* If an AAVSO source says a new intake or format is coming, record it above, with its date.
* Re-read the thread when it changes. It is a moving target.
