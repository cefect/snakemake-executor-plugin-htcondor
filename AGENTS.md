# GitHub Actions workflows

- Before dispatching a GitHub Actions workflow, confirm that this repository's local self-hosted runner is online.
- Use the [gh-runner-registration skill](.agents/skills/gh-runner-registration/SKILL.md) for an offline or missing self-hosted runner, including startup and recovery from a stale registration.
- Dispatch workflows only after GitHub reports the runner online.
- If `gh pr edit` fails on deprecated `projectCards` fields, update PR title/body/labels through `gh api --method PATCH repos/cefect/snakemake-executor-plugin-htcondor/issues/<number>` with a JSON input file.

# Pre-commit validation

- Before committing or pushing changes, run `pre-commit run --all-files` using the repository's configured environment.
- Do not treat syntax compilation, focused tests, or `git diff --check` as substitutes for the full pre-commit suite.
- If pre-commit is unavailable, do not install it automatically; use an existing project environment or container, or report the limitation before committing or pushing.

# Local test environment

- Project skills live in `.agents/skills`, with `.claude/skills` symlinked there.
  The managed sandbox may expose `.agents` as read-only even when the host directory is writable; use approved host execution for authorized skill-directory changes.
- `github_scripts/.snakemake` may be owned by a container user and unwritable locally.
  For isolated dry-run probes, pass the absolute `github_scripts/Snakefile` path with `--snakefile` and a fresh writable directory with `--directory` instead of changing its ownership.
- Conda env `htcondor-plugin` (Python 3.11) has the project installed editable with dev deps (pytest, snakemake, pre-commit, coverage).
- Unit tests: `conda run -n htcondor-plugin python -m pytest tests/`. `integration_tests/` need a live HTCondor AP; rely on CI.
- The default `~/.cache/pre-commit` hook envs are broken (missing `libpython3.11.so`); run pre-commit with a separate cache:
  `PRE_COMMIT_HOME=$HOME/.cache/pre-commit-htcondor-plugin conda run -n htcondor-plugin pre-commit run --all-files`
- If Black stalls in the managed sandbox, stop that run and retry the full suite with approved host execution; the existing hook environments work there.
