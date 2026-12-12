---
name: gh-issue-resolve
description: Prove, scope, and plan the resolution of a GitHub issue for this HTCondor executor plugin fork. Takes an issue URL or number; phase 1 creates changes/<num>_<desc>/plan.md, searches upstream, Snakemake, and our issues for prior art, reproduces the issue against our checkout, and proposes options; phase 2 (after user guidance) adds a Proposed Architecture and phased Implementation Plan. Use when asked to investigate, prove, triage, address, or plan a fix for a GitHub issue.
---

# GitHub issue: prove, address, resolve

Two-phase, stop-and-ask workflow.
Phase 1 ends by returning options to the user; phase 2 starts only after the user picks a direction.
Neither phase implements the fix, commits, pushes, or comments on GitHub unless the user asks.

## 0. Inputs and context

- **Input**: issue URL (`https://github.com/<owner>/<repo>/issues/<n>`) or bare number (defaults to `cefect/snakemake-executor-plugin-htcondor`).
- **Repos to search**:
  - ours: `cefect/snakemake-executor-plugin-htcondor`
  - upstream: `htcondor/snakemake-executor-plugin-htcondor` (also the archive `htcondor/snakemake-executor-plugin-htcondor-archive`)
  - Snakemake root: `snakemake/snakemake`, plus `snakemake/snakemake-interface-executor-plugins` and `snakemake/snakemake-interface-storage-plugins` when the issue touches the executor/storage interface.
- **Fetch the issue** with the REST API (`gh issue view` fails on deprecated `projectCards`):
  ```bash
  gh api repos/<owner>/<repo>/issues/<n> --jq '"#\(.number) \(.title)\n\(.state)\n\n\(.body)"'
  gh api repos/<owner>/<repo>/issues/<n>/comments --jq '.[] | "@\(.user.login) \(.created_at)\n\(.body)\n---"'
  ```
- Record checkout state for the evidence section: `git describe --tags`, `git status --short`, `git worktree list`, and package versions from the `htcondor-plugin` env (`conda run -n htcondor-plugin pip show snakemake htcondor`).

## 1. Phase 1: prove and propose

### 1.1 Create the change directory

- Path: `changes/<issue number>_<short-kebab-desc>/` (e.g. `changes/16_osdf-url-transfers/`).
- Holds `plan.md` plus any working scripts, probes, and captured evidence (logs, emitted submit descriptions/ClassAds).
- Keep secrets, tokens, and signed URLs out of saved evidence.
- Keep bulky logs out; save a trimmed excerpt and note how to regenerate.

### 1.2 Search for prior art

- Use 2–4 keyword sets drawn from the issue (symptom, function names, HTCondor/Snakemake terms).
- Commands:
  ```bash
  gh search issues --repo <repo> "<keywords>" --limit 20 --json number,title,state,url
  gh search prs    --repo <repo> "<keywords>" --limit 20 --json number,title,state,url
  ```
- The search API allows 30 requests/min: batch with `gh search issues --include-prs`, add `sleep 3` between queries, and check `gh api rate_limit --jq .resources.search` after a 403.
- Save raw search output to `prior_art_search.txt` in the change dir.
- Also check upstream branches/commits not in our main (`git log --oneline main..upstream/main`, `git log --all --oneline -S '<symbol>'`).
- Record only relevant hits in a table: repo | # | title | state | relevance (one line).
  If nothing relevant turns up, say so and list the queries used.

### 1.3 Reproduce against our checkout

- Read the relevant code paths first and cite them as `path:line`.
- Prefer the smallest real reproduction:
  1. a standalone probe script in the change dir that calls the real plugin code (e.g. build the submit description for a fabricated job);
  1. a focused pytest run of existing tests;
  1. a dry-run Snakemake workflow (use `--snakefile <abs path>` and a fresh writable `--directory`; see AGENTS.md).
- Live HTCondor AP/EP runs are not available locally; mark anything that needs them as **CI/CHTC-only** rather than claiming it is proven.
- Run with `conda run -n htcondor-plugin python ...` and save stdout to the change dir.
- Record verdict per claim: **confirmed** / **not reproduced** / **partially confirmed** / **untested (needs AP)**, with the evidence link.

### 1.4 Propose options

- 2–4 options, each with: summary, pros/cons, rough size, upstreamability, risks.
- Put them in a **Decisions needed** section with open checkboxes and a recommendation.
- Return to the user with a short chat summary (verdicts + options) and the link to `plan.md`. Stop.

## 2. Phase 2: architecture and implementation plan

- Triggered when the user answers the decisions (in chat or by ticking boxes in `plan.md`).
- Re-read `plan.md` first; the user may have edited it.
- Mark each answered decision **resolved** (leave the checkboxes as a record).
- Add:
  - **Proposed Architecture**: summary of the selected change, a `current | proposed` table (functions, resources/settings, submit attributes, docs, tests), and a nested **Decisions needed** subsection only for new open questions.
  - **Implementation Plan**: numbered phases (e.g. code, unit tests, docs/CHANGELOG, integration/CI, upstream PR), each with concrete steps, files touched, and verification commands.
    Include `pre-commit run --all-files` (per AGENTS.md) and the tests to run.
- Return to the user with a short summary and the link. Stop; implementation is a separate request.

## 3. plan.md template

Follow the user's doc style: numbered headings each followed by a one-line description, skimmable bullets, one sentence per line.

```markdown
# <n>: <issue title>

Plan for resolving <issue url>.

## 1. Summary
<one-line description>

- <2–4 bullets: what is asked, verdict of reproduction, recommended direction>
- **Issue**: <url>
- **Branch**: <name or "not created">
- **PRs**: <links or "none">
- **Related**: <links to related issues found in §2>

## 2. Prior art
Related issues and PRs in our fork, upstream, and Snakemake.

| repo | # | title | state | relevance |
|---|---|---|---|---|

- Queries: <keywords used>

## 3. Reproduction
Evidence against our checkout (<git describe>, snakemake <ver>, htcondor <ver>).

| claim | verdict | evidence |
|---|---|---|

- <findings with `path:line` refs>
  - <details / notes>

## 4. Options
Candidate directions for resolving the issue.

### 4.1 Decisions needed
- <decision context>
  - [ ] **A (recommended)**: ...
  - [ ] **B**: ...

## 5. Proposed Architecture
<phase 2; "not applicable yet: pending decisions in §4" during phase 1>

## 6. Implementation Plan
<phase 2; "not applicable yet: pending decisions in §4" during phase 1>
```

## 4. Guardrails

- No fixes to plugin source in phase 1 or 2; probes live in the change dir only.
- No commits, pushes, PRs, issue comments, or branch creation unless the user asks.
- Check ADRs, docstrings, and `README.md` before proposing changes; flag conflicts as decisions.
- Do not add an `xxx_` prefix or delete earlier change dirs; ask first.
