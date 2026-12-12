---
name: gh-runner-registration
description: Register, recover, start, and verify the CEFTOP25M self-hosted GitHub Actions runner for cefect/snakemake-executor-plugin-htcondor. Use when asked to enable self-hosted routing or when GitHub reports the repository runner offline or missing.
---

# GitHub Actions runner registration

Read the repository's [setup guide](../../../SETUP.md) for the installation, workflow routing, and commands.
For managed execution, use the [runner runbook](../../runbooks/gh-runner-registration.md).

1. Compare the local registration's repository URL, runner ID, and name with GitHub's runner list.
   Keep a healthy registration, start an offline registered listener, or recover a stale registration only after a successful API response confirms the old ID is absent.
   Resolve any conflicting runner name before re-registering.
1. For authorized recovery, confirm Docker readiness and reuse the existing runner installation.
   Confirm its listener has stopped and review the config paths before any local reset.
   Get a fresh repository registration token without printing it and keep the runner's work directory in place.
1. Start or reuse the persistent listener and verify its ID, `online` state, and labels in GitHub.
   If enabling self-hosted routing, confirm `SELF_HOSTED_RUNNER_LABEL=self-hosted` after startup and set it only if needed.
   Keep pull-request jobs on the GitHub-hosted runner.
1. Monitor the GitHub status and listener for the requested interval.
   Report the runner ID, final online and busy state, selector value, and exact tmux attach command.
