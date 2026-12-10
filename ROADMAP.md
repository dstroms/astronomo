# Roadmap

The plan: what each phase delivers, how it is built, and when it is done. **A phase is done when its exit criteria are met, not when every idea in it is explored.** Open questions are parked in the phase that needs the answer. Nothing in a later phase blocks an earlier one.

**Where things live.** This file is the plan, and the only place that says what is next and how each step is built. The mission and the goal: [mission](docs/mission.md). What is real and what is not: [status](docs/status.md). What happened on each night: [field journal](docs/journal.md). Why it is built this way: [decisions](docs/decisions.md). Every document in the repository is listed in the [documentation map](#documentation-map), and a test (`tests/test_docs_linked.py`) fails if one is missing or a link is broken.

## Now

*Last updated 2026-12-07. This block is the starting point when you come back. Update it first, and keep the detail in the phases below and in the journal.*

**The main thread:** one real variable-star file, from a real night, accepted by the AAVSO and sent by a person (Phase 3). A language-model agent that uses the telescope is a separate, experimental track that gates nothing. Both are described under [Direction](docs/mission.md#direction-the-main-thread-and-the-experimental-track).

**Where we are.** Two short (12-frame) variable-star visits finished on a real Seestar S50 Pro on 2026-11-18 (Hat-P-23). The reanalysed magnitudes, 12.145 ± 0.057 and 12.139 ± 0.042, are inside the quoted error of Gaia G 12.162. Pointing correction, autofocus and a local plate solve have worked on the sky. On 2026-11-20 the telescope joined the home network in station mode, after the router was moved off `10.0.0.x`, and one computer reached the telescope, Open-Meteo and the Harvard VizieR mirror together. The hardware check passed. Since then: showing where the telescope must point (2.6) and the retry buttons for a failed outside call (3.1) are built and tested in simulation, and neither has been used on a real night. On 2026-12-06 [bandaid](https://github.com/mwcraig/bandaid), the AAVSO's Seestar photometry tool, was installed and run once on simulated frames only; it refused them, and our real frames lack header keys it reads ([journal](docs/journal.md#2026-12-06-bandaid-tried-on-simulated-frames-desk-run-no-sky)). On 2026-12-07 two full 40-frame missions ran over Alpaca on the home network (RW Cep, then NSV 15465). Neither is usable: one lost its stars to something in the way, the other drifted so that 22 of 40 frames could not be registered ([journal](docs/journal.md#2026-12-07-two-40-frame-runs-on-the-sky-over-alpaca-on-the-home-network)). Not yet seen: a clean 40-frame night, a live AAVSO file, a transit that covers a mid-time, bandaid on a real frame.

**Next, in this order.**

0. **What 2026-12-07 showed:** a plan must survive a failed setup check while its window is open (fixed on branch `fix-15-keep-plan-open`, [#15](https://github.com/dstroms/astronomo/issues/15)); the field must stay registered through a 40-frame sequence (re-solve and recentre every few frames, not once); and the first slew misses by about 2 degrees on every real run, so the local solver is required, not optional ([journal](docs/journal.md#2026-12-07-two-40-frame-runs-on-the-sky-over-alpaca-on-the-home-network)).
1. [Phase 2, first clean night](#phase-2-first-clean-night): keep the telescope awake while connected (2.1) and build the recipe for repeating a night (2.2), both not started, then a 40-frame variable-star visit on the home network with nothing assumed (2.3). The pointing prediction (2.6) is built; use it to place the tripod. **This night is also what the next step needs:** real frames.
2. [Phase 3.2, a real file and a real bandaid run](#phase-32-find-out-what-the-aavso-wants-then-meet-it): run bandaid by hand on real Seestar frames (step 1, a person's task), and put one Extended file through the route that exists today. Post the data with its uncertainty, then ask the AAVSO. The packaging work (steps 2 to 4) waits for the real run and for their answer.
3. The rest of [Phase 3](#phase-3-first-accepted-file): rehearse a retry on a real night (3.1), and the exit criteria.

Transits are [Phase 6](#phase-6-transits). Nothing before it needs one.

## Mission

**Help amateur astronomers contribute meaningfully to real science.** The principles, the direction and the north-star goal are in [mission](docs/mission.md). The levels named below (Visit, A, B, C, D) are defined in [the concrete goal](docs/mission.md#the-concrete-goal-what-astronomo-can-meaningfully-contribute).

## Phases

Eight phases. The order is the path: **a public repository, then a clean night, then a file a network accepts, then claims you can defend, then unattended and automatic running, and only then transits.** Phase 1 is done and is kept under [Completed phases](#completed-phases). Phases 2 and 3 are in sequence. Phases 7 and 8 are later and not yet scheduled.

**How the phases cover the goal's loop** (propose, observe, analyze, test, then submit or rework; the [mission](docs/mission.md) page and the README start from it):


| Step                    | Delivered by                                                                                                                                         |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Propose what to observe | [5.4](#phase-54-plan-the-night-without-a-person) rules in code that a person approves, then [7.1](#phase-7-autonomy) a model proposing within bounds |
| Observe                 | [Phase 2](#phase-2-first-clean-night) a clean night, [Phase 5](#phase-5-unattended-and-automatic) unattended and over many nights                    |
| Analyze                 | [4.1](#phase-4-claims-you-can-defend) honest errors, then [7.1](#phase-7-autonomy) a model accepting or re-observing                                 |
| Test the finding        | [4.2](#phase-4-claims-you-can-defend) claim levels, then [7.2](#phase-7-autonomy) confirmation observations                                          |
| Submit                  | [Phase 3](#phase-3-first-accepted-file) a file the AAVSO accepts, then [8.2](#phase-8-reach) sending after a recorded sign-off                       |
| Rework                  | [7.2](#phase-7-autonomy) follow up, redesign or drop, within hard limits                                                                             |


**How to read a phase.** A top-level phase (Phase 3) has a goal, what is already done, its sub-phases (Phase 3.1, 3.2 and so on) and **exit criteria**: the phase is finished when all of its exit criteria are true, and not before. A sub-phase is one piece of work: a checklist of tasks and a *done when*. Tick a task when it is done, and a phase when its exit criteria are. A finished phase moves to [Completed phases](#completed-phases) at the end, cut down to a short summary and its exit criteria, and its detail goes to the journal. Where a task from the old phase lists went is in the [field journal](docs/journal.md#the-old-phase-lists-phases-1-to-6-as-of-2026-11-20). A sub-phase's *done when* is the exit criterion for the change that does it. How to take one from this file to a merged pull request (tests named first, what to run, how to close it here) is [Adding a feature](CONTRIBUTING.md#adding-a-feature).

**Standing rule, not a task.** The README's status block and limitations say what has been seen on a real telescope and what has not. Keep its phase list in step with this file. It has no checkboxes or dates on purpose, so it should rarely change. Re-read it against this file whenever a phase closes.

### Phase 2: First clean night

**Goal:** one supervised variable-star visit that finishes with nothing assumed, and leaves a recipe that someone else could repeat. The order and commands are in [the first-clean-night runbook](docs/runbooks/first-clean-night.md).

**Done:** connect and hardware check (2026-11-13, again over station mode 2026-11-20); the pointing check, a local plate solve and a corrected slew (2026-11-18, twice); autofocus (2026-11-16); the first-frame view and per-frame watch; a colour term; the 70 degree altitude cap; two 12-frame visits that finished and matched Gaia G (2026-11-18). On 2026-11-20 the telescope was reached over the home network, with the internet reachable at the same time (bench only). Detail: [journal](docs/journal.md).

#### Phase 2.1: Keep the telescope awake while connected

**Why:** a clean night must not end because the scope went to sleep or dropped the connection while the computer was busy or waiting (a weather wait, a slow reduction call, a pause between steps). Today the controller sends a status ping every 8 seconds during long waits inside a mission (`HEARTBEAT_S` in `tools/telescope.py`, marked there as unconfirmed that it is needed). It is a fixed constant, not a setting, and nothing says what the S50 itself does when it is left idle (its own auto-off or sleep timer is not recorded in the [hardware questions](docs/hardware-questions.md)).

- [ ] **Find out what the S50 does when idle,** over Alpaca and station mode: how long until it sleeps, powers down or drops the connection, with the heartbeat off and on. Write the answer into the hardware questions.
- [ ] **Keep it awake for as long as Astronomo is connected,** including waits that today have no ping (between plan start and slew, a weather wait while still connected, a slow outside call during reduction).
- [ ] **An option to turn it off** (a setting, on by default, for example `ASTRONOMO_SEESTAR_KEEP_AWAKE`), for an owner who wants the scope to sleep or who has the app's own timer set. It is listed in [the settings page](docs/configuration.md), and the mission log says which way it was set.
- [ ] **Decide what a long weather wait does.** Keep the scope connected and awake, or park and release it, and wake it later. Park-and-release is safer for the mount and the battery.

*Done when:* in simulation a test shows the ping runs during every kind of wait and stops when the setting is off. On the real scope, a 30-minute idle connection stays alive with the setting on, and what happens with it off is written down.

#### Phase 2.2: A recipe for repeating the observation

**Is this the same as the mission log?** No, though they share a source. The mission log is the account of one night after the fact: what the telescope did and what came of it. A recipe is the opposite direction: everything another person needs to make the same observation, and to know whether they got the same thing. Today the mission record holds much of this but nothing gathers it, and nothing can be turned back into a plan. The recipe is a section of the findings package (1.6) next to the log, and a file a program can read.

- [ ] **What the recipe holds:** the target (name, coordinates, which network list chose it and why), the site, the observing window and the conditions that were accepted, the equipment (telescope model, firmware version, camera settings), the exposure, gain, frame count and cadence, the focus and pointing steps taken and what they measured, the comparison stars, the reduction settings, and the Astronomo version, the settings that were in force (which `Settings.public_dict()` already gathers) and identifiers for the input data (catalogue, release and date).
- [ ] **A human-readable page and a machine-readable file** (`recipe.json`). The page also says which manual steps a person does on the telescope, linking [the runbook](docs/runbooks/first-clean-night.md) rather than copying it.
- [ ] `**python main.py --plan-from-recipe FILE`** creates a plan with the same settings, so a second person (or the same one, next season) repeats the night.
- [ ] This also covers the reproducibility record that was in [Phase 4.2](#phase-4-claims-you-can-defend): code version, config and input data identifiers are stored with each result.

*Done when:* in simulation, a mission's recipe loads into a plan whose settings match the original, a test covers it, and the real clean-night mission has a recipe that was read by someone who did not run it.

#### Phase 2.3: Run the clean visit

- [ ] On the home network, with `ASTRONOMO_ASSUME_CLEAR` unset: 40 frames, a target under about 70 degrees, a forecast the mission fetched itself, the VizieR mirror reached during the run, an AAVSO Extended draft written on that run, and the telescope parked. It is the first time a whole mission runs over station mode. Also unseen: whether the address and the Alpaca switch survive a power cycle. If `seestar.local` stops resolving, look the address up again.

*Done when:* the visit finished with nothing assumed, and the magnitude agrees with the published value within its quoted error, or the disagreement is explained.

**Next clear night: test the fixes from 2026-12-07 on the sky.** None of these has touched the real telescope. All of them work on the simulated sky and in unit tests only. Do them in this order, and write what each one showed in the [journal](docs/journal.md) the same night. Pick a target 40 to 70 degrees up, away from trees and the house, with a published magnitude. Install the local solver first (`solve-field` and the 4108 to 4113 index files; steps in the [first clean night runbook](docs/runbooks/first-clean-night.md), once PR 17 is merged), and set `ASTRONOMO_SEESTAR_TRANSPORT=alpaca` in `.env`.

- [ ] **Field drift ([#19](https://github.com/dstroms/astronomo/issues/19), branch `fix-19-field-drift`).** Run a 40-frame sequence with the defaults (`ASTRONOMO_FIELD_RECENTRE_PX=150`, at most 12 slews). Look for: `Re-centring n/12` lines in the mission log (kind `setup_check`) and `[re-centred]` on the frame lines; the drift in `frame_stats.json` dropping back toward zero after each one; the stack and the stars surviving a slew between exposures (the first thing that could go wrong: the Seestar may restart its own stacking after a goto); frames registering (`reduce_data` registers all 40, or nearly); and the number of slews it took. If the slews do not help or make it worse (a goto can land as far off as the first slew, which SeeVar saw), raise `_FIELD_RECENTRE_PX`, or set it to `0` and compare. Record the drift rate in px a frame: if it is the same every night, a fixed correction may be enough.
- [ ] **First slew miss ([#20](https://github.com/dstroms/astronomo/issues/20)).** Note, for each real run, how far the solved frame 1 is from the target (the pointing check line) against what the mount reports after the slew. 2026-12-07: 57 to 161 arcmin off, one correction slew to 1.4 arcmin. Confirm that the correction still fixes it, and that it needs the solver (`solve-field`) and not the Gaia fallback.
- [ ] **A plan that stops in setup stays open ([#15](https://github.com/dstroms/astronomo/issues/15), PR 18).** Start a plan with the Seestar still off, or the wrong transport, so the first call fails, and check the plan returns to `PLANNED` with the reason and starts again from the Plans page once the cause is fixed. Then check a night that does run to the end still ends `DONE`.
- [ ] **Gaia retry, ESA fallback and the disk cache (PR 17).** With the solver absent for one rehearsal, check the pointing check gets a Gaia answer (VizieR, else ESA), and a second run of the same field reads `data/catalog_cache/gaia/` and does not call out. The 2.9 degree cone still costs about two minutes the first time: note how long it took.
- [ ] **What the night shows about the tree.** RW Cep lost its stars through the run, which fits a tree. Check the target's horizon before the tripod is placed (see 2.6).

#### Phase 2.4: Answer the open hardware questions

- [ ] **Fill the rows this night answers** ([open hardware questions](docs/hardware-questions.md)): the Bayer pattern (row 19), the exposure-start time against a clock (row 20), the longitude sign (row 21), the picture compared with the Seestar app's (row 18), Sun, Moon, altitude and the mount's slew limit against a planetarium (row 15), the free-space and dew checks letting a good night continue, and the dashboard seen showing the first frame. Alpaca selects no filter and has no plate-solve call, so those rows stay open by design. Close the firmware decision box when the Alpaca rows are filled.
- [ ] **See the two cases not yet seen:** a first slew that is already on the chip, and an unsolved frame that stops the night.
- [ ] **See a transient fault on a real run,** a dropped network or telescope link, and check that the mission retries and carries on instead of failing on the first occurrence. The retries are built, and have only met simulated faults. If no fault happens on its own, write down that it was not seen.

*Done when:* every row this night can answer is answered, and the two cases and a transient fault have been seen or are written down as not seen.

#### Phase 2.5: Settle the guessed settings

- [ ] **Decide the two options that are off by default,** with data from this night: a deliberately soft focus (`ASTRONOMO_FOCUS_TARGET_FWHM_PX`, try 3.5 then 0) and a recentring slew (`ASTRONOMO_POINTING_RECENTRE_ARCMIN`, only if an off-centre start loses the target from the chip).
- [ ] **Find out whether the slow trend recurs.** The target gained about 0.12 to 0.15 mag on its comparison stars across a sequence on two nights. Flat frames did not fix it, and the attempt was removed.
- [ ] **Re-set the guessed thresholds from real frames:** focus width, pointing, and the rotation limits (`warn_rotation_edge_px` 1.5, `max_rotation_edge_px` 4).

*Done when:* each option and threshold is either re-set from data or labelled as still a guess in the README.

#### Phase 2.6: Show where the telescope will point, before it is placed

From [issue #3](https://github.com/dstroms/astronomo/issues/3). On 2026-11-13 the capture was aimed through a tree, and that only showed in the frames, after the telescope was set up. Today a saved horizon can refuse a window (`core/interlocks.py`), and the pointing check runs after the first frame. Neither tells a person at the tripod which way the telescope must face. Do this before the clean visit (2.3), so the tripod is placed with the line of sight known.

- [x] **Work out the pointing for a window.** From the site and the target's coordinates, the altitude and azimuth at the start, middle and end of the window, and a short track where the target moves a lot. Azimuth runs from north through east, the same way the horizon is typed. `tools/astrometry.py` (`target_altaz_many`) and `core/site.py` already do the sums.
- [x] **Say it in words a person can use at the tripod:** the compass direction, how high, whether it is climbing, and whether that line crosses the saved horizon. With no saved horizon, give the direction and say that obstacles are not known. If a start or an end time is missing, say that, and draw no point.
- [x] **Show it on a plan before it starts, and on the mission overview for every target that mission will visit.** It is a prediction from the site and the coordinates, not a reading from the mount, and it is labelled that way. It slews nothing, skips no interlock and sends nothing. The horizon gate stays as it is.

*Status (2026-11-29):* the three tasks are built (`core/pointing.py`, `tests/test_pointing.py`, `tests/test_pointing_dashboard.py`). Checked in simulation and against a hand-worked value (a star on the meridian is due south at 90 degrees minus the latitude); not yet used at a tripod, and the horizon a person typed is itself a guess.

*Done when:* in simulation, a plan and a mission each show the direction, height and horizon check for every target, a test covers a target that crosses the saved horizon and one with no horizon saved, and the clean night's tripod was placed using it.

#### Phase 2.7: Try Seestar_Alp as a device backend (a time-boxed evaluation)

[Seestar_Alp](https://github.com/smart-underworld/seestar_alp) is a maintained controller for the Seestar with a telescope-free simulator, and its README describes a scheduler, plate solving, autofocus and an MCP server ([related tools](docs/notes/related-tools.md)). Astronomo's driver has two ways in: the firmware's own Alpaca server, which needs no key and is the one that works today on firmware 9.75, and a JSON-RPC transport that cannot connect to firmware 7.18 or newer, because the key-signed handshake was left out on purpose ([firmware note](docs/notes/firmware-and-authentication.md)). Seestar_Alp is the community tool that implements that handshake. This is an evaluation under [integrate before building](docs/decisions.md#integrate-before-building-own-the-chain-adopt-or-wrap-the-pieces-2026-12-06), not a decision to adopt. **It does not gate the clean night (2.3):** the firmware's Alpaca route works.

- [ ] **Read how it handles what we have open,** for behaviour only (it is GPL-3.0 and no code is copied): how it keeps the scope awake, copes with firmware versions, and what it knows about the Bayer pattern and the focuser. Write what it says into the [hardware questions](docs/hardware-questions.md), labelled as read from its project and not seen on our scope.
- [ ] **Run its simulator and point our Alpaca transport at its device server** (its README gives port 5555 by default). Write down what works unchanged and what fails: connect, slew, capture, focuser, park. Whether its Alpaca server follows the standard closely enough for our transport is not known.
- [ ] **Decide, with reasons:** an optional backend behind the existing telescope interface; replacing our JSON-RPC transport; or leaving the driver as it is. Weigh: it needs Python 3.13 or newer where Astronomo supports 3.10; it is a second service for a new owner to run; its licence; and that it implements the handshake our driver declines. Offering it as a program the owner installs keeps the key out of this repository, but using it is still the owner's decision, as the firmware note says.

*Not in scope:* a real telescope, any key or handshake code here, and copying its code.

*Done when:* a dated decision is written here with what was run, in simulation, against its simulator.

**Exit criteria (all required):**

- [ ] A 40-frame variable-star visit has finished on a physical Seestar, supervised, with nothing assumed, on a star with a published magnitude, and the magnitude agrees within its quoted error or the disagreement is explained (2.3).
- [ ] The 2026-12-07 fixes have been tried on the sky: the field is brought back during a 40-frame sequence and the frames register, the first-slew correction works with the local solver, and a setup failure leaves the plan open (2.3).
- [ ] The driver, frame retrieval and parking are confirmed against real firmware, and the README no longer says "untested" for them. Pointing and focus are verified on the run, and a failed check stops the mission with a clear message (2.3, 2.4).
- [ ] Weather, Sun, Moon, window and altitude checks have been seen working on the real mount, not only in simulation (2.4).
- [ ] A transient network or telescope error does not kill a mission on its first occurrence (built; unproven on a real fault) (2.4).
- [ ] The telescope stays awake for the whole visit with keep-awake on, and it can be turned off (2.1).
- [ ] The clean night's mission has a recipe that loads into a plan with the same settings, and someone who did not run the night has read it (2.2).
- [ ] The README's limitations are updated with what the run showed (2.5).
- [ ] A plan and a mission say which way the telescope must point for each target, before it is placed (2.6).

### Phase 3: First accepted file

**Goal:** we know what the AAVSO wants to receive, and a real file from a real night in that form is accepted by them (level B), reviewed and sent by a person, and a failed outside call never leaves a night stranded. The package to build toward is the starlist that [bandaid](https://github.com/mwcraig/bandaid) writes (3.2): Astronomo's own file is to be derived from that tool, or built so the two work together. Whether the AAVSO accepts that file is still something to find out, not something to assume. The findings package it is sent from is built in [Phase 1.6](docs/journal.md#phase-1-public-release-as-completed-2026-11-21) and the recipe in [Phase 2.2](#phase-2-first-clean-night).

**Done:** the AAVSO observer code, site and Seestar equipment are in the account (2026-11-14). The writer emits AAVSO Extended (`TG` filter code) and a finder image with the target and comparison stars marked. A missing code keeps a file a `DRAFT_`, and simulated files stay `SIMULATED_`.

#### Phase 3.1: Retry buttons

A mission must not sit in limbo because an outside service failed. Today a call to a third party that fails mid-mission can leave a mission half-finished while the data to finish it is already on disk. On 2026-11-18 plan #22 ended that way: the 12 frames were saved, the live reduction could not resolve `vizier.cfa.harvard.edu`, the AAVSO file was `held`, and the magnitude appeared only after `python main.py --reanalyze` was run by hand on another network. The goal is that a failed outside call is a visible, recoverable state, and that a mission can be analysed whenever the data can eventually be fetched. Nothing here changes what is sent: a person still decides, and a retry never sends a held file.

- [x] *Name the state.* Record on the mission which outside call failed (the service, what it was for, when, the error), and show it as its own state ("waiting on Gaia", "waiting on the forecast") instead of a generic hold. It is saved with the mission, so it survives a restart. Built in simulation: `Mission.waiting_on`, `core/outside_calls.py`; the mission page, the Missions list and the mission log name it.
- [x] *A Retry button on the mission page, and `python main.py --retry MISSION_ID` for a terminal.* It repeats only the failed step, from the saved frames and data. It never touches the telescope and never re-takes frames, and it is not offered for a step that needs the mount. It builds on `--reanalyze`, the node retries (`ASTRONOMO_NODE_RETRIES`) and the `held` manifest status. Built in simulation (`core/retry_mission.py`): the catalogue check and the forecast wait can be retried, and the telescope is replaced by an object that raises if it is used.
- [x] *A retry that works finishes the same mission.* Its results and files update in place, the file takes the status its normal rules give it (for example `held` to `draft`), and the log says it was a retry. A retry that fails again keeps the state and the new error. A person presses the button; nothing retries forever on its own.

*Done when:* in simulation, a mission whose Gaia, VizieR or Open-Meteo call fails ends in the named waiting state, the Retry button completes it once the service answers, and a test covers both. On a real night, switch the computer's network off during the reduction on a rehearsal, switch it back on, press Retry, and write down what happened.

#### Phase 3.2: Find out what the AAVSO wants, then meet it

The AAVSO Extended file is the format Astronomo writes today, because it is the published route a person can already upload by hand. It may not be the file to aim at.

**Preferred package (decided 2026-12-06).** Derive Astronomo's AAVSO file from [bandaid](https://github.com/mwcraig/bandaid), or build it so the two work together. bandaid turns a folder of Seestar FITS frames into an AAVSO [starlist](https://github.com/AAVSO/public-utils/tree/main/schemas/starlist): the brightness is measured at Gaia positions, not at sources found in the image. Its README gives the copyright as AAVSO (2026) and the licence as MIT, and it needs Python 3.12 or newer (Astronomo's own tests still include 3.10). A person can also drop frames on its [browser page](https://mwcraig.github.io/browser-photom/). This is the package to build. It does not by itself say the AAVSO will accept the file; that question stays open below, and nothing is uploaded from here.

- [x] **Write down what is known and what is not.** Read the AAVSO's current submission pages, forum and announcements. Record in `docs/notes/` which intake routes exist today (the WebObs upload of an Extended file, the Exoplanet report, anything newer), which are said to be going away or changing, what the new tool or channels are said to be, and whether a format or an API has been announced. Each statement carries its source and the date it was read. Nothing is written as fact that was not read. First pass done 2026-11-28: [the AAVSO intake note](docs/notes/aavso-intake-and-seestar-photometry.md) records one community forum thread; no AAVSO statement about new intake has been found yet, so keep reading the AAVSO's own pages and announcements.
- [ ] **Show the AAVSO, then ask.** *Order (2026-12-06):* the AAVSO is judged more likely to react to data than to questions. That is the owner's reading; the only evidence so far is one forum post that had not been approved and no staff reply (2026-11-28), which fits slow as well as resistant. So: put an Extended file through the route that exists today (it needs no one's permission), post the result with its uncertainty, comparison-star count and known failure modes, say openly that a tool prepared the file and a person reviewed it, and then put the questions. A short direct message to staff is cheap and can go at any time, but nothing waits on it. *The question, as first drafted:* contact their staff (the observer support and technical contacts they publish), and ask: what should a new software tool send, which format and version, is there a validator or a test or sandbox intake, is there an API, who reviews a first submission, and what do they say about an automated source with a person approving each file. Say plainly that the telescope is a Seestar S50 with a 50 mm aperture, what the tool does, and that a person reviews every file. Record the answer, or the lack of one, in the journal. **Status 2026-11-28:** asked in the AAVSO forum thread "Seestar and Photometry"; the post had not been approved and no AAVSO staff had replied. Recheck, and send staff a direct message if there is still no reply.
**What we know about bandaid so far (2026-12-06).** Read from its documentation, then installed and run once on simulated frames. Details and sources are in [the intake note](docs/notes/aavso-intake-and-seestar-photometry.md#source-2-bandaid) and [the journal](docs/journal.md#2026-12-06-bandaid-tried-on-simulated-frames-desk-run-no-sky).

- *What it writes:* one `.star` file per frame, with brightness as background-subtracted counts and a count error for every Gaia star it measures, per colour channel (`TR`, `TG`, `TB`, and `L4`), plus a `qa_manifest.csv`. It writes no magnitudes and does not choose a target or comparison stars. So it does not replace Astronomo's Extended line (a magnitude, its error and the findings summary); the batch would sit beside it.
- *It installs and starts.* In a clean Python 3.12 environment it installs from git (about 160 s) and runs. It needs the network twice: a Gaia query, and a download of its centroiding weights from HuggingFace on first use.
- *Our simulated frames cannot be tried on it, by design.* It refuses `INSTRUME = "Synthetic IMX462"`, and once forced with `--instrument Seestar50` it still needs Seestar-app header keys we do not write. It then queries Gaia and tries to solve each frame against the real sky, which synthetic stars cannot do (0 of 22 solved). That is not a verdict on real frames.
- *Our real frames do not carry what it reads.* Its Seestar50 profile reads `CREATOR`, `PROGRAM`, `BAYERPAT`, `SITELAT`, `SITELONG`, `STACKCNT` and `FILTER` from the header. Our Alpaca writer ([`_write_frame`](tools/seestar_alpaca.py)) writes none of them. Only `CREATOR` is confirmed to stop it; the rest are not yet known to be required.
- *A risk to test first:* its profile expects 2.376 arcsec/pixel and rejects a solve more than 0.5% off. Our own plate solve of the 2026-11-18 frames measured 2.24 arcsec/pixel ([journal](docs/journal.md#2026-11-20-the-telescope-on-the-home-network-bench-only-no-frames)). If real frames solve at 2.24, bandaid may reject them. Nobody has checked this on real frames.

**Plan, in this order.** Each step has a test, and a step that fails stops the ones after it.

- [ ] **1. Run bandaid by hand on real Seestar frames, before any code.** This is a person's task: the real frames (the 2026-11-18 Hat-P-23 visits, or any new night) are not on the development computer. Run `bandaid process FRAMES -o OUT --instrument Seestar50 --user-metadata site.json -v` in a Python 3.12 environment. Record in the journal: which header keys it demanded, whether the WCS solve passed (and the scale it measured), how many frames and stars it kept, how long it took, and whether it flagged "core-replaced" stars. Run it twice, on the frames as the Alpaca writer saved them and on the same frames with the missing header keys added, so we learn which keys matter. *Done when:* the journal says whether our frames work as they are, work with a header fix, or are rejected (and why).
- [ ] **2. Make our frames readable by it (only if step 1 needs it).** Add whatever header keys step 1 proves necessary to the Alpaca frame writer and to the mock writer, behind a test that checks the keys are present, and keep [the frame contract](docs/architecture.md#the-frame-contract) in step with it. Do not guess a value: `BAYERPAT` stays unwritten until [row 19 of the hardware questions](docs/hardware-questions.md) is settled, so take the value from a real Seestar-app file if it has one. *Done when:* a real capture's frames run through bandaid with no flags beyond `--instrument` and `--user-metadata`.
- [ ] **3. Add the `.star` batch as a second package, made by running bandaid (option 1).** The variable-star plugin calls the `bandaid` command in its own Python 3.12 environment on a mission's saved frames, and adds the output folder to the package. The `site.json` it needs (`observer` and `site_elev`) is built from the observer code and site elevation Astronomo already holds. The step is off by default and skipped (with a note, not an error) where bandaid is not installed. If bandaid is missing or fails, it never stops the mission or touches the Extended file: the mission still completes, and the `.star` draft says why it is absent. In simulation the step is stubbed, because simulated frames cannot be solved against the real sky (0 of 22 on 2026-12-06), so a simulated mission shows the draft as `SIMULATED_` with a note rather than running bandaid. `SubmissionDraft` carries one text `content` plus `attachments`, so it needs a small, contained way to say "this folder of files". The existing rules still apply: never `ready` if simulated, a missing observer code keeps it a `DRAFT_`, `sent` stays false. The Gaia call and the weights download are outside calls: name them as waiting states with a Retry, like the others in 3.1. Keep Extended beside it until the AAVSO names a route. *Done when:* a mission with real frames produces both files, and a person can see and review both on the mission page of the dashboard, with the bandaid state (waiting, failed, skipped or done) named there.
- [ ] **4. Decide whether bandaid's counts should replace our reduction (option 2).** Only after step 1 on real frames. Compare its counts against our own green-channel photometry on the same frames and the same comparison stars: the zero-point scatter, the magnitude against Gaia, and the saturated or core-replaced stars each one catches. Writing the `.star` format ourselves (option 3) is not planned: we do not measure thousands of Gaia stars per frame, and the file would be thinner than bandaid's and out of step with the tool the AAVSO maintains. *Done when:* a decision is written here with the numbers.

**Testing required.**

- *No network, runs in CI:* a test that the Alpaca and mock writers emit exactly the header keys bandaid's profile reads (the list in the intake note), and a test of the plugin's bandaid step with the command replaced by a fake that writes a small known `.star` folder. The test covers the three states: bandaid missing, bandaid fails (the draft stays a draft and says why), and bandaid succeeds.
- *Not in CI:* the real run in step 1. Python 3.12 is not in our pull-request job (it runs 3.10, and the daily run covers 3.10 to 3.13), and the Gaia and HuggingFace calls make it slow and flaky.
- *On the sky:* one real mission through steps 1 to 3, with the `.star` folder and the Extended file both reviewed by a person, and the results written in the journal. A clean 40-frame visit ([the first clean night](#phase-2-first-clean-night)) is the natural input.

**Not decided.** bandaid is pre-alpha and calls itself temporary. We have no statement from AAVSO staff that they accept its file, or that they want per-frame counts instead of, or beside, a person's Extended report. Until they answer, steps 1 to 3 are the work to do, and the claim "the AAVSO accepts this" is not made.
- [ ] **Check the file against whatever check exists.** That means the AAVSO's own validator or test intake if they give one. If none exists, check against the published Extended specification and say so, because that is not the same as the AAVSO accepting it. The finder image has not met a real Seestar frame.
- [ ] **A person reviews the package, uploads and records the acceptance.** Astronomo cannot know what a network accepted, and does not guess. If the intake is in flux, a person uploads by hand through the route the AAVSO names, and the response is written down.

*Done when:* the AAVSO's current position is written down with sources and dates, a question has been put to them (after the first file is shown, see "Show the AAVSO, then ask") and the answer (or the silence) recorded, and a target format is chosen. Then, one real file is accepted by the route they name, reviewed and sent by a person, and the AAVSO's response (accepted, rejected or warned, and why) is written in the journal. If the AAVSO has no usable route yet, the first part is the finish: say so here, with the date, and recheck.

#### Phase 3.3: Decide on the AAVSO's comparison-star service

- [ ] Comparison stars are a Gaia ensemble today, not a VSP chart, and a window from the Target Tool is a night, not an eclipse. Calling VSX (period, epoch) and VSP (comparison stars) would fix both. Decide from what the AAVSO says it wants in 3.2, including whether their new tool supplies comparison stars itself.

*Done when:* a decision is written here, with the reason.

**Targets and decision rules (moved here from the mission page, 2026-12-07).**

- *Later target:* at least 90 % of upload files pass the destination's own validator on the first try (the formats are only checked against the published specification today).
- *Decision rule:* if the variable-star magnitudes are systematically wrong and cannot be fixed (frames that are not linear, a floor larger than the quoted error), do not scale that case and say so in the README.
- *Decision rule:* if a network will not take S50 data, the goal for that network is dropped and the file format is kept for others.

**Exit criteria (all required):**

- [ ] What the AAVSO accepts today, and what it has said about its new intake, is written down with sources and dates, and the AAVSO has been asked directly (3.2).
- [ ] One real file, in the format the AAVSO names, is accepted by them, reviewed and sent by a person (level B), and the acceptance is written in the journal (3.2). If they have no usable route yet, this is replaced by a dated note saying so and a date to recheck.
- [ ] In testing, a mission with a failing outside call ends in a named waiting state and the Retry button finishes it (3.1).
- [ ] The file's own failure modes are known: what the AAVSO rejected or warned about, written down (3.2).
- [ ] bandaid has run on real Seestar frames and the result is in the journal (3.2 step 1), and the `.star` batch is either in the package or the reason it is not is written down (3.2 steps 2 to 4).

### Phase 4: Claims you can defend

**Goal:** every result says how sure it is and how it could be wrong, and a claim is stated no more strongly than the evidence allows. Still no language-model changes. This comes before unattended running ([Phase 5](#phase-5-unattended-and-automatic)): a visit nobody watches should already state its error.

#### Phase 4.1: Honest photometry

- [ ] Report aperture dependence as a systematic error, use mid-exposure times, and calibrate the e⁻/ADU assumption for the Seestar.

*Done when:* results carry a quoted systematic error rather than a bare number.

#### Phase 4.2: Science-claim verification

A result may only be stated as strongly as the evidence allows, enforced in code, so neither a template nor the model can overstate it.

- [ ] *Claim levels* with explicit criteria (`detected`, `consistent with known object`, `unidentified candidate`, `independently confirmed`), shown in the mission log, upload-file notes, the findings summary and the dashboard. Nothing is promoted to `independently confirmed` automatically.
- [ ] *Known-answer regression tests* in CI: the ZTF archive replay and a variable-star known answer become committed tests with expected values and tolerances. Transit cases are in [Phase 6](#phase-6-transits).
- [ ] *Injection-recovery and null fields on real frames,* to measure sensitivity and the false-positive rate. Today this exists only on synthetic frames.
- [ ] *Human review gate:* nothing leaves the system without a person signing off on the claim level. The reproducibility record (code version, config, input data) is built in [Phase 2.2](#phase-2-first-clean-night).

*Done when:* every upload file and findings summary states a claim level computed in code from the evidence, known-answer regression tests run in CI, and a measured false-positive rate and sensitivity on real frames are quoted wherever a candidate is reported.

**Exit criteria (all required):**

- [ ] Results carry a quoted systematic error rather than a bare number (4.1).
- [ ] Every upload file and findings summary states a claim level, computed in code from the evidence, and known-answer tests run in CI (4.2).
- [ ] A measured false-positive rate and sensitivity on real frames are quoted wherever a candidate is reported (4.2).

### Phase 5: Unattended and automatic

**Goal:** visits run without someone watching, and the nights are planned without a person making each plan (level C: steady variable-star visits as the regular product). Still no language-model changes. A person still approves what runs, and the interlocks stay in code.

**Done (built and tested in simulation; not seen on the mount):** `python main.py --schedule` lists due plans and resumes a weather wait, and a plan starts only with `--confirm ID` (self-start is off and refused unless `ASTRONOMO_UNATTENDED_CONFIRMED` is set); the plan life cycle and the hand-off from a plan (`--from-plan ID`); rescheduling on weather; free-space, dew and battery checks; the site profile and interlocks; the React dashboard over FastAPI with the Opportunities view, which lists network targets with reachability, a window and a labelled impact estimate, and saves a window as a plan.

#### Phase 5.1: Self-start and multi-day missions

- [ ] **Self-start, only after the owner confirms the mount.** `ASTRONOMO_UNATTENDED_CONFIRMED` is the record that the interlocks and parking have been seen on this mount. Nothing in the repository sets it.
- [ ] **Multi-day missions.** Depends on the scheduler. Watch checkpoint growth (`observations` accumulates in state) and move bulky data out of state if it gets large. This is one mission that survives days. A goal pursued over many nights, with the nights combined, is a campaign ([Phase 5.3](#phase-53-campaigns-one-goal-over-many-nights)).

*Done when:* a multi-night mission starts, sleeps through bad weather, resumes and finishes with nobody touching it.

#### Phase 5.2: Safety for unattended use

- [ ] A window that ends mid-sequence (the window is checked when a target starts), and an automatic obstruction mask (a person can draw a horizon by hand). Retries have only met simulated faults.

*Done when:* a run whose window closes mid-sequence stops cleanly and parks, seen on the mount or in a simulation that models it.

#### Phase 5.3: Campaigns: one goal over many nights

Today a mission is one run: one night, one or a few targets. A **campaign** (a meta mission) is one goal pursued over many nights, for example 15 nights on one variable star, with the nights observed to the same recipe, combined, and packaged together. It builds on the scheduler (5.1), the recipe ([Phase 2.2](#phase-2-first-clean-night)), the findings package ([Phase 1.6](docs/journal.md#phase-1-public-release-as-completed-2026-11-21)) and quoted systematic errors (4.1).

- [ ] **A campaign record.** The target or targets, the goal and its stop rule (a number of nights or visits, coverage of the star's cycle, or an end date), the cadence wanted (for example one visit a night) and the windows allowed. A campaign owns one ordinary mission per night. Each night's mission keeps its own full record and is never rewritten by the campaign.
- [ ] **Hold the setup fixed, and say when it is not.** The same channel, comparison stars, exposure and reduction settings on every night, taken from the recipe. A night observed with different settings is flagged and left out of the combination until a person says otherwise. It is never merged silently.
- [ ] **Combine the nights.** One light curve across nights with every visit kept, and a per-night check that the comparison stars agree from night to night. A night that disagrees is flagged. Anything derived from the combination (a period, a time of minimum) carries the systematic error from 4.1. Nothing is averaged away.
- [ ] **Package the campaign.** One folder: an upload file with every visit as its own line, as today, a campaign findings summary (nights observed, nights lost and why, the combined light curve, and what it does and does not show) and a campaign log. It extends the one-folder-per-mission package in 1.6.
- [ ] **Lose a night without failing.** A cloudy night is recorded as lost, with the reason, and the next window is planned. The campaign ends on its stop rule, not on the first miss.
- [ ] **A campaign page on the dashboard:** nights done, nights lost, the next planned visit and the combined light curve.

*Done when:* in simulation, a 15-night campaign on one star with several cloudy nights finishes; its folder holds one upload file with a line for every observed visit, a combined light curve and a findings summary that names each lost night; and a test shows a night observed with different settings is flagged and not merged. A campaign on the real telescope follows once Phases 2 and 3 are done.

#### Phase 5.4: Plan the night without a person

Today a person reads the Opportunities tab, picks a window, saves it as a plan and confirms it. The aim is that Astronomo proposes the plans and a person approves them. The planner here is rules in code, with no language model. It does not depend on the `generate_hypothesis` node: it works before a mission exists, and a mission started from a plan observes exactly that plan, so `generate_hypothesis` takes the plan's target as given, validates it and writes the rationale. The planner and a run started with no plan both draw on the plugin's `generate_targets`, so there is one candidate list. [Phase 7.1](#phase-7-autonomy) later lets a model rank the same candidates, with this planner as its fallback.

- [ ] **A planner.** On a schedule, or with a command such as `python main.py --plan-tonight`, it reads the same inputs as the Opportunities view (reachability, window, forecast, impact estimate, and the visits any campaign in 5.3 still needs) and writes proposed plans: ranked, with the reason for each. It only proposes. Nothing starts. The same inputs give the same proposals, and a test checks it.
- [ ] **A `PROPOSED` status for plans,** and a dashboard view of proposed plans to approve or reject. Approving uses the existing plan life cycle (`--confirm`). A rejected proposal is remembered, so it is not proposed again.
- [ ] **Limits in code.** A cap on plans per night and per week, no overlapping windows, the site interlocks and the weather forecast respected, and a rule that a proposal cannot lower any interlock.
- [ ] **Optional auto-approval, off by default.** A person can allow plans of one named kind (for example a campaign visit) to be approved without them, and only after the mount has been confirmed (`ASTRONOMO_UNATTENDED_CONFIRMED`, 5.1).

*Done when:* in simulation, with the model off, the planner turns a week of Opportunities and a forecast into proposed plans for a campaign and for ad hoc targets; a person approves one in the dashboard and it runs through `--from-plan`; nothing starts by itself unless auto-approval is on for that kind of plan and the mount is confirmed; and the same inputs give the same proposals.

#### Phase 5.5: Ready for another owner

- [ ] **Package the plate-solver indexes.** Fetch the Seestar index set (Tycho-2 4107 to 4112, about 345 MB) into a data folder and call the operating system's `solve-field`, so another owner does not need this Mac's install. The indexes stay out of the repository.
- [ ] **Contribution panel on the dashboard** (after [Phase 3](#phase-3-first-accepted-file)): timings and magnitudes prepared, reviewed, sent and accepted, from the manifest and a person's own record of acceptance.

*Done when:* a fresh machine solves a frame without this Mac's install, and the panel shows prepared, sent and accepted counts.

**Exit criteria (all required):**

- [ ] A multi-night mission starts, sleeps through bad weather, resumes and finishes with nobody touching it (5.1).
- [ ] The mid-sequence window case is handled (5.2).
- [ ] A campaign over many nights, with some lost to weather, finishes in simulation with one combined package, and a night observed with different settings is flagged and not merged (5.3).
- [ ] With the model off, the planner proposes tonight's plans and a person's approval starts one (5.4).
- [ ] The contribution panel shows prepared, sent and accepted counts, and a second owner can solve frames without this Mac's install (5.5).

### Phase 6: Transits

**Goal:** a known transit observed on the telescope with its mid-time inside its error (level A), a measured timing error, and transit timing as a regular product, kept only while its error bar holds.

**Why later:** a dip of 1 to 2 % is about the size of the noise on a 10-minute stack at V 11 to 12, a transit needs about four hours of tracking on an alt-az mount, and its timing error is not measured yet (the Opportunities page assumes 3 minutes). The variable-star visit is shorter and the signal is far larger, so it goes first. Nothing in Phases 1 to 5 needs a transit.

**Done (simulation):** the transit plugin with differential photometry, field-rotation correction, an AAVSO Exoplanet writer (`Rnflux`), the Opportunities transit lists with a first-light preset and a seven-day cloud forecast per window, and the staleness ranking from ExoClock, Exoplanet Watch and the NASA TTV flag (all fetched live; ExoClock 776 of 776 planets on 2026-11-14). Plugin page: [transit](docs/plugins/transit.md).

**Targets and decision rules (moved here from the mission page, 2026-12-07).** These are targets, not measurements, to be replaced after the first real nights.

- *Timing error:* over all transit timings, the pull `(measured - published ephemeris) / quoted sigma` has a median magnitude of about 1 or less and an RMS of about 1.
- *Useful targets:* at least 75 % of attempted observations are on planets in the top quarter of the staleness ranking, built into short O-C series on a handful of planets rather than scattered points.
- *Yield:* about 20 accepted timings in the first 12 months after level A, a stretch of about 40. That is **tens of good timings a year**, comparable with a dedicated amateur using a small telescope. A single timing from an S50 is unlikely to detect a transit-timing variation on its own.
- *Decision rule:* if level A shows a systematic timing error above about 5 minutes that cannot be fixed (field rotation, no flat frames, the S50's own timing), do not scale up transits and say so in the README. The variable-star case does not depend on that result.
- *Decision rule:* if the pull RMS is clearly above 1 and cannot be explained, the quoted timing errors are fixed or the file is not offered, whatever the yield.

#### Phase 6.1: Observe a known transit (level A)

- [ ] Cover the mid-time and time on either side. Use a deep, well-known planet (the first-light preset). The run is only a verification if the answer is known beforehand. The checklist is [the first-transit runbook](docs/runbooks/first-transit.md).

*Done when:* the mid-time agrees with the published ephemeris within its combined error and within about 3 minutes.

#### Phase 6.2: Measure the timing error

- [ ] **Write the timing error down** (open hardware question 14) and replace `ASTRONOMO_TRANSIT_ASSUMED_ERR_MIN` (default 3 minutes) in the impact estimate with it.
- [ ] **Error calibration:** the pull RMS over timings is about 1. Build a short O-C series on a handful of planets (for example 5 planets with at least 4 timings each over a season) rather than scattered points.

*Done when:* the Opportunities estimate uses the measured error, and the pull RMS is reported with the planets it came from.

#### Phase 6.3: An AAVSO Exoplanet report

- [ ] From the real frames, with the first frame attached and the target (T) and comparison stars (C) marked, through whatever check the AAVSO provides for exoplanet reports (confirm in 3.2 that one exists and that the report format is still current). The header has an empty `#DETREND_PARAMETERS=` that has not been checked.

*Done when:* the report passes the AAVSO's validator.

#### Phase 6.4: Field rotation over a long series

- [ ] Measure field rotation across the long series, re-set the rotation limits from it, and keep or refuse the light curve on the result.

*Done when:* the limits are set from a real series and the keep-or-refuse rule is tested.

#### Phase 6.5: Build a set of known answers

- [ ] **A known-answer set for transits:** a deep, clean real transit, a shallower real transit and a real night with no transit, so the tests cover both "does it miss a weak signal" and "does it invent one". Add a physical-model cross-check (limb-darkened, from published parameters). The pipeline's trapezoid duration reads short on a limb-darkened transit, so fit a physical shape or label the number as a trapezoid duration.

*Done when:* the tests cover a weak signal and an empty night, and the duration is either fitted or labelled.

#### Phase 6.6: Networks

- [ ] ExoClock asks for 5-inch-class telescopes and will not list a Seestar, so Astronomo applies its own brightness and depth limits. Find the route for Exoplanet Watch submissions.

*Done when:* the route for at least one network is written down.

**Exit criteria (all required):**

- [ ] A transit on a physical Seestar covers the mid-time, and the result agrees with the published ephemeris (level A) (6.1).
- [ ] The timing error is measured and the Opportunities estimate uses it (6.2).
- [ ] An AAVSO Exoplanet report from the real frames has passed the AAVSO's own validator (6.3).
- [ ] The decision rules hold: if the systematic timing error is above about 5 minutes and cannot be fixed, do not scale up transits and say so in the README. If the pull RMS is clearly above 1 and cannot be explained, fix the quoted errors or stop offering the file.

### Phase 7: Autonomy

**Goal:** give the language model a small amount of real authority inside the deterministic graph, safely; then test findings and loop; then measure which model to use. The graph stays the orchestrator and the safety spine ([why](docs/decisions.md#orchestration-deterministic-graph-not-an-llm-agent-current-state-2026-10)). Needs the claim levels from Phase 4 and the scheduler from Phase 5.

#### Phase 7.1: Bounded decisions

- [ ] Split the model call out of `generate_hypothesis` into its own node, so it is replaceable, skippable and testable alone. Add per-node model settings (`LLM_`* overrides).
- [ ] `propose_mission`: choose and order targets from the plugin's candidate list, as a model-assisted step in the planner ([5.4](#phase-54-plan-the-night-without-a-person)) and in a run started with no plan. A run started from a plan keeps its planned target. Schema-constrained output, validated in code, allowlist only, with the rule-based planner from [Phase 5.4](#phase-54-plan-the-night-without-a-person) as the fallback.
- [ ] Experiment design: extend it so the model can propose how to observe (exposure, frame count, cadence) within bounds each plugin declares. Code validates every value and falls back to the plugin's default plan.
- [ ] `evaluate_data`: after `reduce_data`, decide accept, re-observe once, or skip, from the digest only. The fallback is always accept.
- [ ] Show the model's rationale in the proposed-plan view that 5.4 builds (targets, order, rationale).

*Done when:* the split node, `propose_mission` and `evaluate_data` run in real and simulated missions, with invalid or missing output falling back to today's behaviour; the model never calls hardware, and a test enforces that; per-node model selection works; a plan outside a plugin's bounds is rejected and replaced.

#### Phase 7.2: Close the loop

- [ ] A post-analysis decision node with a fixed set of actions (`done`, `follow_up`, `redesign`, `drop`), schema-constrained, with `done` as the fallback.
- [ ] Hard limits: a maximum number of rounds per mission and per target, a wall-clock and token budget, and a rule that the loop cannot lower any safety interlock. The loop ends in code, never because the model says so.
- [ ] Confirmation observations: an independent re-observation is the test of a finding. Nothing is promoted past `unidentified candidate` without one.
- [ ] A rework record (why each round happened) shown on the mission page, and loop-aware state that keeps each round's observations separate.

*Done when:* in simulation, a mission follows up a marginal candidate, confirms or rejects it on the second round, and stops at the round limit if it does not converge; an invalid decision falls back to `done`; a test shows the loop cannot bypass any interlock; every mission log lists the rounds and the final claim level.

#### Phase 7.3: Measure the models

- [ ] Fixtures and scoring: expected-against-chosen target order, and accept or reject accuracy on labelled reductions.
- [ ] Same-task comparison (which model is best at a task) and cross-task comparison (one orchestrating model with others on subtasks).

*Done when:* a written result picks default models per node, with the fixtures committed so it can be repeated.

**Exit criteria (all required):**

- [ ] Phases 7.1, 7.2 and 7.3 are each done by their own "done when".
- [ ] A test shows that no model output can reach the hardware or lower a safety check.
- [ ] With the model switched off, every mission still behaves as it did before this phase.

### Phase 8: Reach

**Goal:** expand what the system can do. Each item is large or vague, or depends on trust earned in earlier phases. Define it properly before starting it. The exit criteria below are provisional, and are to be rewritten when Phase 7 is done.

**Done:** the frontend migration (2026-11): React over `/api/v1`, Streamlit removed.

#### Phase 8.1: Plugin directory UI

- [ ] List available plugins and what they do. Fold it into the Opportunities view rather than a separate page.

#### Phase 8.2: Sending, per network

The preparation is done. Depends on claim levels and confirmation observations.

- [ ] Check each format against the destination's own validator where one exists, and watch for format changes (AAVSO Exoplanet v0.62, Extended v1.2 and ADES 2017 were current when written, and the AAVSO is building new intake, see [3.2](#phase-32-find-out-what-the-aavso-wants-then-meet-it)).
- [ ] A human sign-off gate that records who approved which file, then optional sending (AAVSO WebObs, MPC).
- [ ] More destinations, each researched first: the Exoplanet Transit Database, the Transient Name Server, and any BAA list with a public endpoint.

#### Phase 8.3: More Pro-Am science cases

- [ ] Asteroid light curves, comets, and supernova or nova follow-up (level D, which reuses the variable-star photometry). The candidates and what each needs are in [science options](docs/notes/science-options.md#appendix-candidate-science-cases-for-a-50-mm-telescope). Rubin follow-up has not been run live, and most alerts are fainter than a 50 mm telescope reaches. The asteroid plugin proposes no anomalies, and the Rubin plugin screens only for outbursts.
- [ ] **A credible "unidentified" for asteroids** (moved here from the old Phase 4, because it needs the asteroid plugin on the real sky and that plugin is a draft): consult SkyBoT and the MPC, link visits across nights, and measure sensitivity on real frames. Without this, no discovery claim is allowed.

*Done when:* the case chosen has produced a file a network accepted, and any asteroid "unidentified" track in a real-sky run has been checked against SkyBoT and the MPC.

#### Phase 8.4: An MPC observatory code, only if the reach allows it

- **Decided 2026-11-20: Astronomo moves forward without an MPC code.** Nothing before this phase needs one, and the asteroid plugin keeps writing `DRAFT_` ADES files until one exists.

- [ ] The rule needs ten numbered near-Earth asteroids fainter than magnitude 16, each on two nights, which a 50 mm telescope may not reach. Measure the reach first. If it is realistic, build the qualifying ADES file: station `XXX`, the `Long./Lat./Alt.` comment, 3 to 5 positions each with magnitudes. Notes: [mpc-observatory-code.md](docs/notes/mpc-observatory-code.md).

#### Phase 8.5: Multi-telescope coordination

- [ ] Needs the scheduler and a decision about whether telescopes are separate missions or one plan.

**Exit criteria (provisional; all required):**

- [ ] A second science case (level D) has produced a file that a network accepted.
- [ ] A file has been sent through a network's real channel after a person's recorded sign-off (8.2).
- [ ] A plugin written by someone other than the author runs and is listed in the plugin directory (8.1).
- [ ] Each remaining item above is either built to its own "done when", or dropped here with a reason.

## Completed phases

Finished phases, kept short. The detail and the dates are in the [journal](docs/journal.md); the exit criteria stay here as the record that each phase closed.

### Phase 1: Public release

**Goal (met):** the repository can be made public without surprises. A stranger can install it, read an honest README, and know what is unproven.

**Closed 2026-11-21.** The one data set without a stated licence was removed. The README has a dashboard screenshot, a small architecture diagram and a status block audited against what has been seen on a real telescope. A NumPy 2.5 bug was fixed, CI covers Python 3.10 to 3.13 daily, and the README names the versions. The documentation has one home per topic, the plugins that are not ready are marked as drafts, and a mission writes its upload files, a findings summary and a mission log into one `results/` folder. The repository is public, private vulnerability reporting is on, and a ruleset protects `main` and requires `frontend` and `tests (Python 3.10)`. Every part, with its numbers: [journal](docs/journal.md#phase-1-public-release-as-completed-2026-11-21).

**Exit criteria (all required):**

- [x] Phases 1.1 to 1.6 are done, or waived by the owner in this file. Done 2026-11-21: every box in 1.1 to 1.6 is ticked and each *done when* is met.
- [x] A mission produces a findings package (upload files, findings summary, mission log) with no LaTeX needed (1.6). LaTeX is gone; the findings summary is open. Done 2026-11-21: `python main.py --simulate` into a scratch folder wrote the upload files, `findings_<night>.md` and `mission_log_<night>.md` into one `results/` folder, and the dashboard's API returned the findings with their table, caveats and checks.
- [x] The repository is public (1.7), and the main branch requires the tests to pass. Done 2026-11-21: the repository is public and the "Protect Main" ruleset requires `frontend` and `tests (Python 3.10)`.
- [x] A person who has only read the README can say what has been run on a real telescope and what has not. Done 2026-11-21: the README was read again after the 1.5 cut and the 1.6 change. Its status block says two short visits have finished and names what has not been seen (a clean 40-frame night, a whole mission over station mode, a live AAVSO file, a transit), and the plugin table marks the two drafts and `transit_finder` as simulation only.

## Backlog

Ideas worth keeping that block nothing. The first seven belong to the Opportunities page and the site profile, and each says what it would answer. The rest are loose ends from Phase 1 and small dashboard items.

- [ ] **Forecast overlay for the coming week.** Show the live forecast (cloud cover and wind, from the weather client a mission uses) next to each window in the next seven days, labelled with its age.
- [ ] **Climate odds per window.** From the site's history (Open-Meteo's historical cloud cover, cached per site and month), turn "a chance" into "a chance with odds" and show the expected number of usable windows. Both are estimates and are labelled so.
- [ ] **Sky darkness.** A Bortle class (typed in, cheapest) or a light-pollution atlas lookup (check the licence), to set how faint a target the site can reach, which today is one fixed V limit.
- [ ] **Where the network has gaps.** Ask whether this site's longitude covers transits few other observers can, if the networks publish their observer lists.
- [ ] **More than one site.** Several named profiles, one active, and each plan, mission and upload file remembering the site it was made for.
- [ ] **Ask the telescope.** Read the site from the telescope instead of typing it, and warn when it disagrees with the saved site. Needs the real hardware to check.
- [ ] **Measure the horizon instead of typing it.** Import a Stellarium landscape or a phone panorama, or take it from a night's plate-solved frames.
- [ ] **Mark the target on the findings page's finder image.** The finder image is the stretched first frame with no stars marked; the transit upload file already carries its own marked field image. A marked finder image needs the plate solution and the comparison stars the light curve used.
- [ ] **Revisit the two draft plugins.** `asteroid_finder` and `rubin_followup` are kept as drafts instead of deleted. Decide whether to delete them if keeping four plugins green slows Phases 2 to 5.
- [ ] **Show when a mission ran on its overview.** From [issue #2](https://github.com/dstroms/astronomo/issues/2). The mission page says whether a run finished and how many visits it made, not when it started or ended. Show "ran from ... to ..." in both the Simple and Technical views: the wall clock of the run, in UTC, labelled as such, with a replay's survey clock and a plan's window kept separate. A mission still running, paused or orphaned shows its start and says it has not ended, and a missing start or end is said to be missing. `created_at` and `updated_at` are not that span, so the start and end need to be recorded on the mission when it starts and when it reaches a final status. Nothing is sent and no interlock changes.
- [ ] **Look at the dashboard's findings view in a browser.** The Documents tab and the Summary link are covered by render tests and a scripted check of the API, and nobody has looked at them on a screen yet.

## Documentation map

Every document is listed here, with what it is for and where it connects to this roadmap. **Adding a document means adding a row.**


| Document                                                                               | What it is                                                                                                               | Roadmap link                                                                                                                                             |
| -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [README.md](README.md)                                                                 | Front page: mission, status, quick start, plugins, phase list                                                            | [Mission](#mission), [Phases](#phases)                                                                                                                   |
| [CONTRIBUTING.md](CONTRIBUTING.md)                                                     | Ground rules, setup, how to add a feature, how to help and report                                                        | [Phase 1](#phase-1-public-release)                                                                                                                       |
| [AGENTS.md](AGENTS.md)                                                                 | Short notes for an AI assistant: follow CONTRIBUTING, branch and commit conventions                                      | [How to read a phase](#phases)                                                                                                                           |
| [.github/pull_request_template.md](.github/pull_request_template.md)                   | The checklist a pull request fills in: roadmap item, what was run, what is verified                                      | [How to read a phase](#phases)                                                                                                                           |
| [SECURITY.md](SECURITY.md)                                                             | How to report a safety or security problem privately, and what is on purpose                                             | [Phase 1](#phase-1-public-release)                                                                                                                       |
| [docs/runbooks/aavso-observer-code.md](docs/runbooks/aavso-observer-code.md)           | AAVSO account, observer code, site and equipment                                                                         | [Phase 3](#phase-3-first-accepted-file): the AAVSO account, code, site and equipment                                                                     |
| [docs/notes/firmware-and-authentication.md](docs/notes/firmware-and-authentication.md) | Why the JSON-RPC handshake is not implemented, and which Alpaca server the driver uses                                   | [Phase 2](#phase-2-first-clean-night): the firmware decision                                                                                             |
| [docs/notes/mpc-observatory-code.md](docs/notes/mpc-observatory-code.md)               | MPC observatory-code rules and whether a 50 mm scope can meet them                                                       | [Phase 8](#phase-8-reach): the MPC code                                                                                                                  |
| [docs/hardware-questions.md](docs/hardware-questions.md)                               | Open hardware questions on the Alpaca path, including what the 2026-11-13 night answered                                 | [Phase 2](#phase-2-first-clean-night): the hardware rows                                                                                                 |
| [docs/runbooks/first-clean-night.md](docs/runbooks/first-clean-night.md)               | The runbook for the first clean night: a 40-frame variable-star visit on a real Seestar, and which results to write down | [Phase 2](#phase-2-first-clean-night): the clean night                                                                                                   |
| [docs/notes/science-options.md](docs/notes/science-options.md)                         | Every science option compared: success odds, value, and how much Astronomo already covers                                | [Phase 8](#phase-8-reach): which case to build next                                                                                                      |
| [docs/runbooks/first-transit.md](docs/runbooks/first-transit.md)                       | The first transit mission: what it needs, the checklist, and what has to be true before it is worth a night              | [Phase 6](#phase-6-transits)                                                                                                                             |
| [docs/connect-a-seestar.md](docs/connect-a-seestar.md)                                 | How a Seestar S50 Pro was connected: station mode, the router trap, the telescope's own Wi-Fi, the smoke test            | [Phase 2](#phase-2-first-clean-night): the network for the clean night                                                                                   |
| [docs/real-hardware.md](docs/real-hardware.md)                                         | What is untested, safety interlocks, smoke test, retries, setup checks                                                   | [Phase 2](#phase-2-first-clean-night)                                                                                                                    |
| [docs/real-data.md](docs/real-data.md)                                                 | Archive replays, mission clocks, live-client checks against real services                                                | [Phase 4](#phase-4-claims-you-can-defend), [Phase 5](#phase-5-unattended-and-automatic) and [Phase 6](#phase-6-transits): replays and live-client checks |
| [docs/configuration.md](docs/configuration.md)                                         | Every setting and where settings come from                                                                               | all phases                                                                                                                                               |
| [docs/architecture.md](docs/architecture.md)                                           | The full diagrams, how a mission runs, code layout, mission log writer, telemetry                                        | [Architecture evaluation](docs/decisions.md#architecture-evaluation-astronomo)                                                                           |
| [docs/architecture/telescope-control.md](docs/architecture/telescope-control.md)       | How a visit commands the Seestar: Alpaca slew, one focus, the frame-1 correction, and drift re-centre                    | [Phase 2](#phase-2-first-clean-night)                                                                                                                    |
| [docs/api.md](docs/api.md)                                                             | Versioned HTTP API (`/api/v1`): the contract for any frontend                                                            | [Architecture evaluation](docs/decisions.md#architecture-evaluation-astronomo)                                                                           |
| [docs/status.md](docs/status.md)                                                       | What is real on a real telescope and what is not yet, and the eight-stage loop as it stands today                        | [Now](#now)                                                                                                                                              |
| [docs/journal.md](docs/journal.md)                                                     | Field journal: what happened on each real night, what was found, and the detailed notes behind the old task lists        | [Phases](#phases)                                                                                                                                        |
| [docs/mission.md](docs/mission.md)                                                     | What Astronomo is for, what it holds itself to, the direction, the north-star goal and the levels used here               | [Mission](#mission)                                                                                                                                      |
| [docs/dashboard.md](docs/dashboard.md)                                                 | The dashboard's pages and design rules (colour, type, charts), and what is still open                                    | [Phase 1.5](docs/journal.md#phase-1-public-release-as-completed-2026-11-21): replaced the old design package                                                                                    |
| [docs/decisions.md](docs/decisions.md)                                                 | Why it is built this way (participation over discovery, a deterministic graph) and the architecture strengths and gaps   | [Phase 7](#phase-7-autonomy)                                                                                                                             |
| [docs/models.md](docs/models.md)                                                       | Choosing a language model, cost controls, the data firewall                                                              | [Phase 7](#phase-7-autonomy)                                                                                                                             |
| [docs/writing-a-plugin.md](docs/writing-a-plugin.md)                                   | The plugin contract and how to simulate your experiment                                                                  | [Phase 8](#phase-8-reach)                                                                                                                                |
| [docs/plugins/transit.md](docs/plugins/transit.md)                                     | The transit plugin: what its numbers mean                                                                                | [Phase 6](#phase-6-transits)                                                                                                                             |
| [docs/plugins/asteroid.md](docs/plugins/asteroid.md)                                   | The asteroid plugin                                                                                                      | [Phase 8](#phase-8-reach)                                                                                                                                |
| [docs/plugins/rubin.md](docs/plugins/rubin.md)                                         | The Rubin follow-up plugin                                                                                               | [Phase 8](#phase-8-reach)                                                                                                                                |
| [docs/plugins/variable_stars.md](docs/plugins/variable_stars.md)                       | The variable-star plugin: one magnitude per visit, and what a listed window is                                           | [Phase 2](#phase-2-first-clean-night) and [Phase 3](#phase-3-first-accepted-file)                                                                        |
| [docs/notes/aavso-intake-and-seestar-photometry.md](docs/notes/aavso-intake-and-seestar-photometry.md) | What is known about what the AAVSO accepts, bandaid, and the header keys it reads; what is not yet known | [Phase 3.2](#phase-32-find-out-what-the-aavso-wants-then-meet-it) |
| [docs/notes/related-tools.md](docs/notes/related-tools.md) | Other Seestar tools (bandaid, Seestar_Alp, Seestar AstroLab AAVSO) as their READMEs describe them, and where Astronomo differs | [Direction](docs/mission.md#direction-the-main-thread-and-the-experimental-track), [Phase 3.2](#phase-32-find-out-what-the-aavso-wants-then-meet-it) |
| [docs/plugins/variable-star-feasibility.md](docs/plugins/variable-star-feasibility.md) | Why variable-star photometry is the stronger case than transits: evidence, the site census, and the risks still open     | [North star](docs/mission.md#north-star-take-part-in-collaborative-pro-am-science), [Phase 2](#phase-2-first-clean-night)                                |


