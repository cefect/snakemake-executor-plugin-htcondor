# GitHub Actions runner operations

## 1. Registration and startup

Use the [setup guide](../../SETUP.md) for preflight, stale registration recovery, and verification.
The [gh-runner-registration skill](../skills/gh-runner-registration/SKILL.md) applies when registering, enabling, or recovering the CEFTOP25M listener for this repository.

## 2. Managed CEFTOP25M execution

Use approved host execution for GitHub API calls if managed networking blocks the status check.
A failed API call cannot establish that a runner registration is missing.
Registration and startup also require approved host execution because the runner writes configuration, helper files, and diagnostics outside the repository.
These execution approvals apply to the specific operation and leave the user's authorization scope in place.

Start `run.sh` in the named tmux window from the setup guide so it has a persistent terminal after the command ends.
When using the execution tool for startup, request `tty=true` and check tmux before launching a listener to avoid duplicates.

Verify the pane reaches `Listening for Jobs` and the registration is `online` in GitHub.
Check the same runner ID in subsequent status samples and report `busy` if it picks up a job.
Use [the issue log](../../issues.md) for prior failure signatures and verification.

These steps apply to the CEFTOP25M WSL installation and the managed workspace.
Recheck the host and execution requirements if the installation moves or the runner becomes a managed service.
