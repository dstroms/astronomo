# Mission and goal

What Astronomo is for, what it holds itself to, and the levels the roadmap uses. This page changes a few times a year. The plan that gets there, and what is next, is the [roadmap](../ROADMAP.md). The levels used in the roadmap (Visit, A, B, C, D) are defined in [the concrete goal](#the-concrete-goal-what-astronomo-can-meaningfully-contribute).

## Mission

**Help amateur astronomers contribute meaningfully to real science.**

Astronomo is a free, open, auditable pipeline that makes this ordinary for a Seestar owner. It takes targets from the networks' own lists, observes them under supervision, reduces them honestly, and writes a file the network accepts. A person decides what is sent. Variable-star photometry comes first; transit timing has its own later phase ([Phase 6](../ROADMAP.md#phase-6-transits)) because its error bar is harder to make true.

**What we hold ourselves to**

1. **Honest error bars over impressive numbers.** A quoted error that is true is worth more than a precise-looking one that is not, and the pipeline's errors are tested against known answers.
2. **Serve what the networks ask for.** Targets come from their priority lists and output is in their formats. We do not chase novelty.
3. **A person decides what leaves the system.** Astronomo prepares files and never sends them.
4. **Easy, documented and auditable.** A new owner reaches a first useful night without reading the code, and anyone can check why a target was chosen, how a number was derived and what a file claims.
5. **Open.** Free to use, with a plugin interface so other science cases can join. The Seestar S50 comes first.
6. **No claim beyond the data.** No discovery claims.

## Direction: the main thread and the experimental track

*Drafted 2026-12-06 from a discussion of what this project is for. The owner reviews and changes it; it is not a plan until the roadmap says so.*

**The main thread.** A Seestar owner's measurements, from the telescope to a file a network accepts, with a person in charge of what is sent. [Phases 2 and 3](../ROADMAP.md#phase-2-first-clean-night) serve it, and the first test is level B: one real file accepted by the AAVSO. It comes first because the other goals rest on it: data nobody trusts are not worth teaching, adopting or automating.

**Who it is for.** First, its author, who runs the telescope. Then other Seestar owners who want their data to count. The first sign of adoption is someone else running it on a real night and having a file accepted, and the way to find them is to show data, not to describe a plan.

**The experimental track (a language-model agent that uses the telescope).** Kept apart from the main thread so neither slows the other, and it gates no phase.

- It explores judgment under ambiguity (is this frame usable, why did a solve fail, which target is worth tonight), not scheduling a deterministic rule can already do.
- Tool use by an AI assistant on a Seestar already exists: Seestar_Alp's README describes an MCP server for it ([related tools](notes/related-tools.md)). What could be new here is the judgment and its measurement.
- It starts in replay and simulation, on recorded nights, and does not touch the mount or a file that leaves the system until [Phase 7](../ROADMAP.md#phase-7-autonomy)'s bounds exist. **Not started: no experiment, length or success measure is set yet.**

**Evidence follows what a change can break.** The mount, the interlocks and anything that leaves the system are held to the conservative bar on this page. An experiment on recorded data may move quickly and be rough, and says so.

**Show, then ask.** The AAVSO is more likely to react to data than to questions: an Extended file through the route that exists today, results posted with their uncertainty and the method said openly, then questions ([Phase 3.2](../ROADMAP.md#phase-32-find-out-what-the-aavso-wants-then-meet-it)). **Education** comes from the same work: each night's findings, log and runbook, and the [journal](journal.md).

## North star: take part in collaborative Pro-Am science

**Astronomo does not try to discover things a survey will find anyway. It takes part in the networks where amateur data is wanted, does the job those networks have asked for, and hands back a file they can ingest.**

- **Targets come from the networks' own priority lists** (the AAVSO Target Tool, ExoClock, NASA Exoplanet Watch, the Minor Planet Center, public Rubin alerts), and the list, task and reason are recorded on each target. The README has the list with links.
- **The default product is a database-ready upload file** (AAVSO Extended, AAVSO Exoplanet Report, or MPC ADES) that a person reviews and sends. Simulated or replayed data can never be marked ready.
- **Variable-star photometry is the stronger case on this telescope** and comes first. Evidence and risks: [variable-star feasibility](plugins/variable-star-feasibility.md) and [the plugin](plugins/variable_stars.md).

Where each stage of the loop (propose, set up, run, collect, analyse, find, test, submit or rework) stands today is in [status](status.md#the-loop-stage-by-stage).

### The concrete goal: what Astronomo can meaningfully contribute

**One S50 will not change a field, and this roadmap does not pretend it will.** What one small telescope can honestly be is a reliable contributor of routine, well-calibrated measurements on the targets a network says need them most, run with so little effort that a second and third observer could do the same. The larger contribution is a free, open, auditable pipeline other S50 owners can run, which makes documentation, an honest error model and an easy first night part of the goal.

| Level                     | Target                                                                                                                                                                         | Phase                                                |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------- |
| **Visit**                 | One variable-star magnitude on a real S50 that agrees with a published brightness within its quoted error, and the file path works                                             | [2](../ROADMAP.md#phase-2-first-clean-night)         |
| **B. First contribution** | One real upload file accepted by a network's database, reviewed and sent by a person                                                                                           | [3](../ROADMAP.md#phase-3-first-accepted-file)       |
| **C. Steady**             | Variable-star visits as the regular product                                                                                                                                    | [5](../ROADMAP.md#phase-5-unattended-and-automatic)  |
| **A. Validated transit**  | One known transit whose mid-time agrees with the published ephemeris within its combined error and within about 3 minutes, and the whole path (target, file, validator) works | [6](../ROADMAP.md#phase-6-transits)                  |
| **D. Further case**       | Supernova or nova follow-up, which reuses the variable-star photometry, reaching level B. Other cases: [science options](notes/science-options.md)                            | [8](../ROADMAP.md#phase-8-reach)                     |

The goal can fail honestly: the decision rules (when a case is not scaled, and what is said in the README) are with their phases, in [Phase 3](../ROADMAP.md#phase-3-first-accepted-file) and [Phase 6](../ROADMAP.md#phase-6-transits).

**Not goals:** discovery claims, scientific papers, sending anything without a person's review, or competing with survey telescopes on faint targets (NEOCP astrometry, most Rubin alerts).
