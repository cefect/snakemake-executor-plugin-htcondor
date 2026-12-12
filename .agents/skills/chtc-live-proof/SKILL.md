---
name: chtc-live-proof
description: Run a live proof of an executor branch or PR on the CHTC Access Point (ap2002) over SSH from CEFTOP WSL, using the cefect/snakemake-htcondor-proofs demo repo. Creates or reuses a small proof workflow, runs an isolated trial against the exact executor commit, verifies worker ClassAds and outputs, and records evidence in the change dir. Use when asked to prove, live-test, or verify a PR/branch on CHTC, an AP, or real HTCondor EPs.
---

# CHTC live proof

Run one isolated trial of a proof workflow on ap2002 against an exact executor commit and record the evidence.
Complements `gh-issue-resolve` (plan §"manual CHTC check").

## 0. Inputs and prerequisites

- **Input**: PR number, branch, tag or SHA of `cefect/snakemake-executor-plugin-htcondor`; optional issue number for the change dir.
- **Host rules**: read `instructions/shards/hosts/chtc-ap2002.md` in agent_instructions_cef (`/mnt/e/LS/09_REPOS/01_COMMON/agent_instructions_cef`) first.
  - Never start tmux on the AP; the controller is a local-universe job.
  - Check user RSS before AP work (`ps -u sbryant8 -o rss=`); stay under the 6 GB cap.
  - Export `TMPDIR=/home/sbryant8/tmp` in every remote command.
- **SSH alias**: `ap2002-chtc-vpn` (via the Windows VPN gateway); `ap2002-chtc` only works on the campus network.
  Use `ssh -o BatchMode=yes` and wrap calls in `timeout`.
- **Demo repo**: `/home/sbryant8/LS/09_REPOS/snakemake-htcondor-proofs` on the AP (GitHub `cefect/snakemake-htcondor-proofs`); read its `README.md` and `AGENTS.md`.
- **The ref must be pushed**: resolve a PR to its head branch (`gh api repos/<repo>/pulls/<n> --jq .head.ref`) and confirm with `git ls-remote origin <ref>`.

## 1. Prepare the proof

1. `git -C <demo repo> pull --ff-only` on the AP; check `git status` is clean.
1. Reuse `proofs/<issue>_<desc>/` if one exists; otherwise author a new one per demo `README.md` §4.
   - Keep it minimal: two or three rules, payload generated on the EP, small manifests returned to the AP.
   - Rules grep their own `$_CONDOR_JOB_AD` for the executor-emitted attributes under test and fail fast.
   - `check.sh` re-checks via `condor_history`, writes `evidence/`, and exits nonzero on any FAIL.
   - Use a fresh remote object name per trial (derive it from `config["trial"]`).
   - Create the remote upload parent directory once (e.g. `mkdir -p /staging/...`); do not rely on the plugin creating it.
1. Author locally (scratchpad), `bash -n` every script, then copy with `tar | ssh` and commit in the demo repo.
   Push the demo repo only when the user has authorized it.

## 2. Run the trial

Run each step as a separate remote command from the demo repo root.

```bash
d=$(bin/new_trial.sh <proof> <ref>)   # executor checkout + trial.env + README
bin/preflight.sh "$d"                 # import path must be the trial checkout; dry run
bin/submit.sh "$d"                    # local-universe controller
```

- Review the preflight before submitting: `executor_module=` must sit under `$d/executor/`, and the planned job counts must match the proof.
- Monitor for at most 2 minutes total (`condor_q -nobatch <cluster>`, `tail` of `controller.stderr`), then hand off with:
  - `ssh ap2002-chtc-vpn 'tail -F <d>/controller.{stdout,stderr} <d>/jobdir/snakemake-rules.log'`
  - the expected `result.txt` and `evidence/` paths.

## 3. Collect and record

When `result.txt` exists (a later invocation if monitoring expired):

1. Read `result.txt`, the `[controller]` lines of `controller.stdout`, the check output (PASS/FAIL/INFO lines), and `evidence/worker_*.ad`.
1. On FAIL: diagnose from `controller.stderr`, `jobdir/snakemake-rules.log` (holds, transfer errors) and worker `.err` files in `jobdir/`; fix the proof or report the executor defect; rerun as a **new** trial.
1. Copy the small evidence into the executor repo: `changes/<issue>_<desc>/live_proof/<trial>/` (`result.txt`, `preflight.txt`, `worker_*.ad`, check output, `repeat_dryrun.txt`).
   Keep the bulky logs on the AP and record their paths.
1. Update the plan's manual-check section: trial id, executor SHA, proofs repo SHA, PASS/FAIL table, hosts and transfer windows, links.

## 4. Guardrails

- Read-only on production checkouts (e.g. `USFloods_inference*`); proofs live only in the demo repo.
- Deleting staging objects or old `runs/` trials needs explicit user approval; list them with `find … -print` first.
- No commits or pushes to the executor repo, and no PR comments, unless the user asks.
- Do not install packages on the AP; the trial checkout shadows the installed plugin via `PYTHONPATH`.
