# cef's README

.gitignored

cef's fork of the snakemake-executor-plugin-htcondor plugin

switched to working on `main` for workflows

- CHTC's fork [upstream](https://github.com/htcondor/snakemake-executor-plugin-htcondor)

list branches:

```bash
git branch -r --list 'upstream/*'
```

compare changes of upstream/main against ours (deploy)

```bash
git fetch upstream main
git diff upstream/main
```

synchronize upstream main against origin/main

```bash
git fetch upstream main

git merge upstream/main
```

## setup

### GH Actions

This fork has four workflows: `CI`, `Torture Test`, `Tag -> prerelease -> TestPyPI`, and `Publish to PyPI`.
`CI` and `Torture Test` use the local runner for pushes to `main` and manual runs when `SELF_HOSTED_RUNNER_LABEL` is set.
Pull-request jobs and jobs with no configured label use `ubuntu-latest`.

- `CI`: Runs pre-commit checks, submits a basic HTCondor job, and runs the unit and integration tests with coverage.
- `Torture Test`: Builds a central manager, Access Point, and Execution Point pool to test file transfer and partial shared-filesystem behavior.
- `Tag -> prerelease -> TestPyPI`: Validates a version tag, creates a prerelease, builds the package, and publishes it to TestPyPI.
- `Publish to PyPI`: Builds the package and publishes it to PyPI when a prerelease is promoted to a release.

Follow the [runner setup guide](SETUP.md) to register or recover the CEFTOP25M runner, start its listener, and verify workflow routing.

## publish a new tag

get the name of all tags on the repo:

```bash
git tag -l
```

create and push a new tag:

```bash
git tag -a v2026.10.28 -m "v2026.10.28"
git push origin v2026.10.28
```
