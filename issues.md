# Project issue log

## 1. Stale CEFTOP25M runner registration

| Date | Status | Environment |
| --- | --- | --- |
| 2026-12-11 | Recovered | CEFTOP25M WSL, Actions runner `2.337.0`, GitHub CLI `2.45.0` |

- **Failure:** The listener reported `The runner registration has been deleted from the server`.
  - GitHub listed zero repository runners while the local installation still held runner ID `22`.
  - The managed workspace could not connect to `api.github.com`; the same status check worked with approved host execution.
- **Recovery:** Cleared the stale local configuration with `config.sh remove --local`, registered the existing installation as ID `23`, and started the listener in `gh-runner-htcondor:runner`.
  - GitHub reported the new runner online with `self-hosted`, `Linux`, and `X64` and assigned a queued `main` job.
  - `SELF_HOSTED_RUNNER_LABEL` was already `self-hosted`. [Repository runner settings](https://github.com/cefect/snakemake-executor-plugin-htcondor/settings/actions/runners)
- **Procedure:** See the [setup guide](SETUP.md) and [managed execution runbook](.agents/runbooks/gh-runner-registration.md).
