## Roadmap item

<!-- Which item is this for, e.g. "Phase 2.6" or "Backlog: ...". Link the issue if there is one. -->

## Why

<!-- The observing problem this solves, in a sentence or two. -->

## What I ran

- [ ] The whole `pytest` suite
- [ ] `python main.py --simulate --fast` (if it touches a mission)
- [ ] `cd frontend && npx tsc --noEmit && npm test` (if it touches `frontend/`)

## Verified and not verified

<!-- "Tested only in simulation" is a good thing to write. Say what depends on a real Seestar and has not been seen on one. -->

## Checklist

- [ ] New tests fail without the change, and cover the edges (missing data, nothing set)
- [ ] Nothing is sent, and no interlock is weakened (or the reason is given above)
- [ ] The roadmap is ticked with a dated note, and the README's test count and phase list are still true
- [ ] A new document has a row in the roadmap's documentation map

See [Adding a feature](../CONTRIBUTING.md#adding-a-feature).
