# Notes for an AI assistant working in this repository

Follow [CONTRIBUTING.md](CONTRIBUTING.md): the ground rules and [Adding a feature](CONTRIBUTING.md#adding-a-feature) apply to you as they do to a person. [ROADMAP.md](ROADMAP.md) is the master document. Do not repeat its rules here.

Working conventions from the owner:

* One new branch per roadmap item, prefixed `cursor/`, named for the work.
* Stage only the files you worked on. Write a short commit message that names the roadmap item (`Roadmap: Phase 2.6`).
* Do not push, open a pull request or merge unless asked.
* Run the whole suite before you say a change is done, and say what you did not run.

Running things here: use `.venv/bin/python -m pytest -p no:cacheprovider`. For `frontend/`, use Node 18 or newer.
