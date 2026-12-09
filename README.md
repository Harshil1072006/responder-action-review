# Responder Action Review

AI-assisted portfolio demo using fictional data. Checks fictional incident handoff entries for missing support and conflicts with the previous decision.

## Demo output

![Terminal output from the extended responder-action-review example](docs/terminal-preview.png)

Captured from the extended synthetic fixture. The [full JSON output](verification/extended.output.json) is clickable and copyable.

## Run

Requires Python 3.10 or newer. No packages, credentials, or network access required.

```bash
python3 main.py examples/demo.json
python3 -m unittest discover -v
```

The command takes one JSON document and writes one deterministic JSON report. Malformed input exits 2 and does not emit a misleading success report.

## Design and fixture

Input contains an evidence catalog and a chronological action ledger. The reviewer sorts by UTC timestamp and ID, follows each incident independently, and applies a transition model from open through triage, containment and closure. A handoff must include the same owner recorded by the current case state, a different new owner, a next action, and a known evidence reference. A valid handoff updates the owner only after all its fields pass. Invalid decisions are reported without altering accepted history.

## Limits

The policy is illustrative, not a recommended incident process or proof that an action was physically performed. Human review is still required.

## Extended design

Each action emits the UTC timestamp, actor, prior and resulting case snapshots, disposition and evidence references. Evidence incident scope and capture time are checked when present. A stale expected state or invalid handoff cannot mutate a case. Timestamps tie-break by action ID; sequence is reproducible but does not prove source ordering. This report does not authenticate evidence or operate production incident systems.

This is an AI-assisted, offline demonstration with synthetic input. It does not access a live target.

```sh
python main.py examples/extended.json
python -m unittest discover -v
```

## Reproduce the results

Run `python3 main.py examples/extended.json` to replay the extended case. Compare the output with [the captured result](verification/extended.output.json). Run `python3 verification/replay.py` to verify both fixtures against the captured output. The [verification record](verification/result.json) records fixture and output hashes.
