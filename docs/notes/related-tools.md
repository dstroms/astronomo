# Related Seestar tools: what each one does, and how Astronomo differs (read 2026-12-06)

**Why this page exists:** a visitor, and the author, should be able to see what already exists before asking what
Astronomo is for. This page records what three related projects say about themselves, and where Astronomo overlaps or
differs. It is a first pass. Everything about another project here comes from its own README, read on 2026-12-06.
Nothing was installed or run except bandaid ([the journal](../journal.md#2026-12-06-bandaid-tried-on-simulated-frames-desk-run-no-sky)).
A README not mentioning something is weak evidence that the tool does not do it, and each of these projects changes.

## What each project says it is

| Project | What its README says it is | Licence | Starts from | Ends with |
| --- | --- | --- | --- | --- |
| [bandaid](https://github.com/mwcraig/bandaid) (AAVSO) | Turns a folder of Seestar FITS frames into AAVSO `.star` starlists: counts per Gaia star, per colour channel. "A temporary Smart Telescope photometry solution"; pre-alpha. | MIT | Seestar FITS frames | One `.star` file per frame and a QA manifest. No magnitudes. |
| [Seestar_Alp](https://github.com/smart-underworld/seestar_alp) (Smart Underworld) | A standalone controller for command, control and scheduling of the Seestar S30 and S50 and their Pro variants: a web UI, a device server that exposes an ASCOM Alpaca API, a command-line tool and Python library (`ssalp`), and an MCP server (with a Claude Code plugin) so an AI assistant can point, image and schedule. Park, move to horizon, reboot and shutdown always need the user's explicit confirmation. Has a telescope-free simulator. The MCP server wraps the project's own client and talks to a running Seestar_Alp device server (default port 5555), not to the telescope; its tools include goto, plate solve, autofocus, stacking, the last image, schedules, polar alignment and horizon checks. Needs Python 3.13 or newer. | GPL-3.0 | A person, or an AI assistant, choosing what to point at | Images and a schedule. Photometry and AAVSO files are not described in its README. |
| [Seestar AstroLab AAVSO](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO) (CosmoBehemothych) | A Windows tool that converts the Seestar's own photometry CSV into an AAVSO Extended file, with an outlier filter, a saturation check on the Seestar's reference stars, a light-curve lab (Lomb-Scargle, box least squares) and a target radar. Says it sends no images, only brightness numbers. | MIT | The Seestar app's own photometry CSV | An AAVSO Extended file for WebObs. |
| The Seestar's own photometry (firmware) | Not a project to read. Community reports in the [AAVSO forum thread](aavso-intake-and-seestar-photometry.md#source-1-seestar-and-photometry-aavso-forum) say it picks about 15 reference stars and writes a summary CSV. Unverified. | n/a | The telescope's own stacking | A summary CSV |

## Where Astronomo overlaps and where it differs

| Question | Astronomo | Others (as read) |
| --- | --- | --- |
| Choosing what to observe | Takes targets from the networks' own lists, ranks them in code, checks window, altitude, Sun, Moon and weather, and records why a target was picked. | Seestar_Alp schedules what a person or an assistant chooses. The other two start after the observing. |
| Controlling the telescope | Over ASCOM Alpaca, under interlocks written in code, with a simulator. | Seestar_Alp does this, with a web UI, standalone packages, a wiki, a Discord and releases. This is an overlap, not a difference. |
| Reducing the frames | Its own differential photometry on a Gaia comparison ensemble, with a colour term, and a quoted error it tests against known answers. | bandaid measures counts at Gaia positions with a plate solve per frame. AstroLab reduces nothing: it works from the Seestar's CSV. |
| The file for the AAVSO | One Extended line per visit a person reviews. A `.star` batch is planned through bandaid ([Phase 3.2](../../ROADMAP.md#phase-32-find-out-what-the-aavso-wants-then-meet-it)). | bandaid writes `.star`. AstroLab writes Extended from the Seestar's CSV. |
| A person in charge of what is sent | Nothing is ever sent; every file is a draft until a person reviews it, and simulated data can never be marked ready. | Both write files. The READMEs read do not describe either one sending them. |
| An AI assistant using the telescope | Not built. A model today writes one rationale and decides nothing about safety or files. | Seestar_Alp already ships an MCP server for exactly this, with confirmation for physical actions. |

## What this suggests (drafted; the owner decides)

* **The chain is the difference, not any one piece.** Targets from the networks, the weather and site gate, the reduction,
  an honest error and a draft for a person to review: as far as these READMEs say, no one project here does all of
  it. Each piece alone has an existing alternative, so this is a claim about the combination.
* **Telescope control is not where Astronomo is distinct.** Seestar_Alp is a maintained controller with a community, and
  Astronomo's own Alpaca driver is a supporting part.
* **Tool use by an AI assistant on a Seestar already exists.** So if an experimental agent track is run
  ([Direction](../mission.md#direction-the-main-thread-and-the-experimental-track)), what could be new is not the tool
  use. It is the judgment and its measurement: how an agent's calls compare with deterministic code on recorded nights,
  inside the bounds in this repository. That is a narrower claim than "an AI uses a telescope".
* **Seestar_Alp is also the tool that implements the key-signed handshake** for firmware 7.18 and newer, according to the
  sources in [the firmware note](firmware-and-authentication.md); Astronomo's driver declines to. Offering Seestar_Alp as
  a program the owner installs would keep that key out of this repository, but using it stays the owner's decision. Whether
  to try it as a device backend is [Phase 2.7](../../ROADMAP.md#phase-27-try-seestar_alp-as-a-device-backend-a-time-boxed-evaluation).
* **Do not copy code from Seestar_Alp.** It is GPL-3.0 and Astronomo is Apache-2.0, so code cannot move between them
  without a licence decision. Reading it for protocol behaviour is a different matter, and should be recorded.
* **bandaid is the AAVSO's own, and may be the route the AAVSO prefers for Seestar data**; that is not confirmed
  ([intake note](aavso-intake-and-seestar-photometry.md#source-2-bandaid)). If it becomes so, the part of Astronomo that
  is not replaceable is the choice of what to observe and the review-first packaging around it.
* **AstroLab's saturation check is worth reading against ours.** The intake note already flags that Astronomo does not
  reject a saturated comparison star by pixel value ([Phase 4.1](../../ROADMAP.md#phase-4-claims-you-can-defend)).

## What was not read

* Seestar_Alp's wiki and source, and how it models the telescope. Its main README and its MCP README are the sources
  here (its command-line README was fetched but not read).
* AstroLab's installer and its methods beyond the README. Its claims about "verified" reports are its own and are not
  checked.
* SeeVar, which the [journal](../journal.md#making-the-data-usable-findings-from-the-v0381-and-and-hat-p-23-runs)
  mentions as reviewed for focus and pointing, was not re-read for this page.
* The ASCOM and NINA ecosystem generally, and any other Seestar tool a visitor might know.
