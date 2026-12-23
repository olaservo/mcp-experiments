# Written in Blood

Tasks, scorer and first checks for [Written in Blood](../../docs/experiments/2026-12-23-written-in-blood.md).

- `tasks/`: 16 tasks and an example. `request.md` is what the agent is asked. `tests.blood` is hidden from it. `reference.blood` has to pass and `wrong/*.blood` has to fail. Several tests are adapted from Blood's own ([MIT](https://github.com/anomalyco/blood/blob/v0.0.20/LICENSE)), as `based_on` in `meta.json` says.
- `check.py`: runs those programs. `runner.py` is the part inside the container and `scorer.py` starts it.
- `probe.py`: one request for each task with no manuals and one with the pages it needs. No tools.

The scorer needs an image built from the `Dockerfile` as `blood-scorer:local`, and `BLOOD_DIR` with the Blood v0.0.20 release and its repository at that tag.
