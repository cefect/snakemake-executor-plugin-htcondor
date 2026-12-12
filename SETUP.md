# Self-hosted GitHub Actions runner setup

## 1. Runner and workflow routing

| Setting | Value |
| --- | --- |
| GitHub repository | `cefect/snakemake-executor-plugin-htcondor` |
| Runner host and name | `CEFTOP25M` (WSL, Linux x64) |
| Existing installation | `/home/cefect/LS/09_REPOS/04_TOOLS/gh_runner/actions-runner-htcondor` |
| Actions variable | `SELF_HOSTED_RUNNER_LABEL=self-hosted` |
| Runner labels | `self-hosted`, `Linux`, `X64` |

`CI` and `Torture Test` use the configured runner label for pushes to `main` and manual dispatches.
Pull-request jobs use `ubuntu-latest`.
Keep manual self-hosted runs on trusted refs, since jobs can access the runner host. [GitHub secure use reference](https://docs.github.com/en/actions/reference/security/secure-use#hardening-for-self-hosted-runners)

The runner needs Docker Engine, Docker Compose, and Docker Buildx, including `docker buildx bake`.
Use the existing CEFTOP25M installation.
`linstat1` only has Podman, and its `linstat1-usf-lin1` runner is scoped to `cefect/USFloods_inference`.

## 2. Check the existing registration

Start Docker Desktop and verify the Docker interfaces from CEFTOP25M WSL.

```bash
docker version
docker buildx version
docker buildx bake --help
docker compose version

RUNNER_REPO=cefect/snakemake-executor-plugin-htcondor
RUNNER_DIR=/home/cefect/LS/09_REPOS/04_TOOLS/gh_runner/actions-runner-htcondor
cd "$RUNNER_DIR"

./config.sh --version
# Inspect only the registration identity and work directory.
if [ -f .runner ]; then
  jq '{agentId, agentName, gitHubUrl, workFolder}' .runner
fi
gh api --paginate "repos/$RUNNER_REPO/actions/runners?per_page=100" \
  --jq '.runners[] | {id, name, status, busy, labels: [.labels[].name]}'
```

- If the local ID is online in GitHub, proceed to the routing check in section 4.
- If the local ID is registered but offline, start the existing listener in section 4.
- If a matching name has a different ID, identify the live installation before changing either registration.
- If the API confirms that the local ID is absent, and the stale config belongs to this repository, use section 3.
- If the API succeeds and both local config and the matching GitHub registration are absent, use section 3 and skip local removal.

## 3. Register or recover the runner

GitHub can remove an inactive runner while leaving its local configuration in place. [GitHub runner removal policy](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/remove-runners)
Use the existing installation and keep its `_work` directory.
Confirm no listener is running from this directory before clearing stale configuration.

Check `./config.sh remove --help` for `--local`, which is supported by runner version `2.337.0`.
For stale configuration only, review these file paths before running the local reset.

```bash
find .runner .credentials .credentials_rsaparams -depth -type f -print
```

```bash
./config.sh remove --local
```

Request a fresh repository registration token with an admin-authenticated `gh` session and pass it through the runner's environment input. [GitHub registration token API](https://docs.github.com/en/rest/actions/self-hosted-runners#create-a-registration-token-for-a-repository)

```bash
(
  set +x
  set -e
  registration_token=$(gh api --method POST "repos/$RUNNER_REPO/actions/runners/registration-token" --jq '.token')
  test -n "$registration_token"
  ACTIONS_RUNNER_INPUT_TOKEN="$registration_token" ./config.sh --unattended \
    --url "https://github.com/$RUNNER_REPO" --name CEFTOP25M --work _work
)
```

If using the [GitHub runner settings](https://github.com/cefect/snakemake-executor-plugin-htcondor/settings/actions/runners/new), select Linux / x64 and enter the fresh token in the interactive `./config.sh --url "https://github.com/$RUNNER_REPO"` prompt.
Keep tokens out of command history, logs, project files, and chat.

## 4. Start the listener and enable routing

Inspect existing tmux windows and reuse the listener if it is already running for this installation.
To start it, run the following from CEFTOP25M WSL.

```bash
tmux list-sessions
tmux new-session -d -s gh-runner-htcondor -n runner -c "$RUNNER_DIR" ./run.sh
```

Attach with `tmux attach-session -t gh-runner-htcondor:runner` and detach with `Ctrl-b d` to leave the listener running.
After `Listening for Jobs`, confirm the registration is `online` and advertises `self-hosted`.

```bash
gh api --paginate "repos/$RUNNER_REPO/actions/runners?per_page=100" \
  --jq '.runners[] | {id, name, status, busy, labels: [.labels[].name]}'
gh variable list --repo "$RUNNER_REPO" --json name,value \
  --jq '.[] | select(.name == "SELF_HOSTED_RUNNER_LABEL")'
```

If the repository variable is absent or has a different value, set it after the runner is online.

```bash
gh variable set SELF_HOSTED_RUNNER_LABEL --repo "$RUNNER_REPO" --body self-hosted
```

## 5. Validate workflow routing

When workflow validation is requested, confirm the runner is online, then dispatch `CI` from `main`.
After CI passes, repeat for `Torture Test`.
One listener runs one job at a time.

```bash
gh workflow run CI --repo "$RUNNER_REPO" --ref main
gh run watch --repo "$RUNNER_REPO"
```

```bash
gh workflow run 'Torture Test' --repo "$RUNNER_REPO" --ref main
gh run watch --repo "$RUNNER_REPO"
```

## 6. Prior `linstat1` investigation

The investigation staged unregistered files at the paths below.
Review any cleanup separately before removing them.

```text
/home/s/sbryant8/LS/09_REPOS/gh_runners/htcon-plugin-lin1
/tmp/sbryant8/actions-runner-linux-x64-2.338.0.tar.gz
/tmp/sbryant8/gh_runners-work/htcon-plugin-lin1
```

These paths exclude the registered `linstat1-usf-lin1` runner.
