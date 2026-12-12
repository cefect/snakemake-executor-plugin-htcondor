# 16: Preserve OSDF input URLs and support per-output URL transfer remaps

Plan for resolving https://github.com/cefect/snakemake-executor-plugin-htcondor/issues/16.

## 1. Summary

Phases 1 (prove and propose) and 2 (architecture and plan) are **complete**.
Implementation and local verification (§6.1–6.3) are **complete**.

- **Ask**: pass `osdf://` (and similar) URLs through `htcondor_transfer_input_files` untouched, and add a way to send a worker-relative output to a URL destination instead of back to the AP.
- **Verdict**: all code-path claims **confirmed** against `v2026.10.28-1-ge25ffd0`; live OSDF plugin behaviour is **untested here (needs CHTC AP)**.
- **Upstream**: `htcondor/main` has the same `normpath` and no-override logic; no existing issue or PR covers URL transfers.
- **Selected**: option **A** (URL passthrough for inputs + a new explicit source→URL output-mapping resource `htcondor_transfer_output_urls`).
- **Issue**: https://github.com/cefect/snakemake-executor-plugin-htcondor/issues/16
- **Project context**: https://github.com/cefect/USFloods_inference/issues/357
- **Branch**: `16-input-urls`
- **PRs**: none
- **Related**: htcondor#48/#49 (remap quoting), snakemake#4034 (executor-handled I/O), htcondor#51 (raw `htcondor_submit_*` attributes)

## 2. Prior art

Related issues and PRs in our fork, upstream, and Snakemake.

| repo | # | title | state | relevance |
|---|---|---|---|---|
| cefect/…-htcondor | [PR 13](https://github.com/cefect/snakemake-executor-plugin-htcondor/pull/13) | Opt-in AP directory marker preparation (#12) | merged | last change touching output transfer/remaps; marker prep iterates `transfer_output_files` |
| htcondor/…-htcondor | [48](https://github.com/htcondor/snakemake-executor-plugin-htcondor/issues/48) / [PR 49](https://github.com/htcondor/snakemake-executor-plugin-htcondor/pull/49) | `transfer_output_remaps` must be a quoted string | closed / merged | defines the current `"a = b; c = d"` emission format we must extend |
| htcondor/…-htcondor | [PR 51](https://github.com/htcondor/snakemake-executor-plugin-htcondor/pull/51) | allow submission of raw and site-specific attributes | merged | origin of the `htcondor_submit_*` "never override executor values" rule that blocks a remap override |
| htcondor/…-htcondor | [56](https://github.com/htcondor/snakemake-executor-plugin-htcondor/issues/56) / [PR 58](https://github.com/htcondor/snakemake-executor-plugin-htcondor/pull/58) | Snakefile-relative `script:` paths | open / merged | same `_get_files_for_transfer` path-normalisation area |
| htcondor/…-htcondor-archive | [PR 50](https://github.com/htcondor/snakemake-executor-plugin-htcondor-archive/pull/50) | Harden file transfers | merged | introduced explicit per-file outputs + remaps |
| snakemake/snakemake | [4034](https://github.com/snakemake/snakemake/issues/4034) | executors handle file transfer for `shared-fs-usage: none` | open | upstream framing: executor-managed transfers vs storage plugins |
| snakemake/snakemake | [PR 2921](https://github.com/snakemake/snakemake/pull/2921) | `can_transfer_local_files` in executor interface | merged | interface hook this plugin relies on |

- No issue or PR mentions `osdf`, `pelican`, or URL transfer in any of the searched repos.
- No Snakemake OSDF/Pelican storage plugin was found via `gh search repos`.
- Queries: `osdf`, `pelican`, `url`, `url transfer`, `transfer_output_remaps`, `transfer_input_files`, `normpath url`, `htcondor transfer`, `htcondor url`, `storage remote file executor`.
  - Raw output: [prior_art_search.txt](prior_art_search.txt) (the first pass hit the 30/min search rate limit; the second throttled pass completed).

## 3. Reproduction

Evidence against our checkout (`v2026.10.28-1-ge25ffd0`, snakemake 9.27.0, htcondor bindings 24.12.24).

| claim | verdict | evidence |
|---|---|---|
| C1 `osdf:///x` in `htcondor_transfer_input_files` becomes `osdf:/x` | **confirmed** | probe `C1_C2_input_url` |
| C2 URL input triggers local "does not exist" warning | **confirmed** | probe `C1_C2_input_url.warnings` |
| C3 duplicate URL inputs deduplicated | **confirmed** (after mangling) | probe: URL listed twice, emitted once |
| C4 `htcondor_submit_transfer_output_remaps` cannot replace/extend generated remaps | **confirmed** | probe `C4_remap_override`: debug log `Skipping htcondor_submit_transfer_output_remaps override` |
| C5 URL in `htcondor_transfer_output_files` produces a nonsense entry + remap | **confirmed** | probe `C5_output_url`: `osdf:/… = /test/workdir/osdf:/…` |
| C6 HTCondor bindings accept intact URLs in input list and remaps | **confirmed (local parse only)** | probe `C6_submit_parse` |
| C7 OSDF plugin selected on EP, 1 GiB round trip | **untested (needs CHTC AP)** | issue reports a passing isolated prototype |
| no-URL baseline | **passes** | 307 unit tests pass: [baseline_pytest.txt](baseline_pytest.txt) |

- Probe: [probe_url_transfers.py](probe_url_transfers.py) → [probe_url_transfers.out.json](probe_url_transfers.out.json).
  - Runs the real `Executor` methods via `tests/conftest.py` helpers; no schedd needed.
  - Rerun: `conda run -n htcondor-plugin python changes/16_osdf-url-transfers/probe_url_transfers.py`
- **Input mangling**: `_add_file_if_transferable` calls `normpath(file_path)` before dedup, shared-FS and existence checks (`snakemake_executor_plugin_htcondor/__init__.py:381`, `:409`).
  - `normpath` collapses `//` so `osdf:///ns/f` → `osdf:/ns/f`.
  - All input sources share this gatekeeper (`job.input`, `htcondor_transfer_input_files`, scripts, `job_wrapper`).
- **Output remaps**: built only from `transfer_output_files`, each mapped to an AP filesystem path via `ap_output_destination` (`__init__.py:82-86`, `:883-911`).
  - No resource exists to name a URL destination for a given worker-relative source.
- **Override block**: `htcondor_submit_*` keys are skipped when the executor already set that key (`__init__.py:1643-1657`); this is a deliberate upstream rule (PR 51).
- **Emission**: inputs are `sorted` and comma-joined; remaps are `"; "`-joined and wrapped in quotes (`__init__.py:1536-1554`).
  - A URL containing `,`, `;` or `"` would corrupt these lists; needs validation.
- **Directory markers**: `_prepare_directory_markers` iterates `transfer_output_files` (`__init__.py:1676`); a URL-destined output must not be treated as an AP directory.

## 4. Options

Candidate directions for resolving the issue.

| option | inputs | outputs | size | upstreamable | main risk |
|---|---|---|---|---|---|
| **A** passthrough + explicit mapping resource | URL schemes bypass `normpath`/FS checks | new `htcondor_transfer_output_urls` resource merged into list + remaps | M (≈150 LOC + tests + docs) | yes, additive | new resource surface to validate |
| **B** passthrough + merge raw remaps | same as A | let `htcondor_submit_transfer_output_remaps` append to generated remaps | S | weaker: breaks PR 51 "never override" rule | string-level merge; collisions hard to detect |
| **C** inputs only | same as A | none (keep manual workarounds) | XS | yes | issue's manifest/two-EP use case still blocked |
| **D** storage-plugin route | Snakemake-tracked OSDF objects | Snakemake-tracked | L, separate project | n/a | no existing plugin; out of scope for executor |

- **A**: matches the issue's production interface (explicit source mapping, no basename inference).
  - Pros: validated, testable, keeps PR 51 rule, upstream-friendly.
  - Cons: largest of A–C.
- **B**: quick, but users must hand-write HTCondor remap syntax and the executor cannot validate collisions with its own remaps.
- **C**: unblocks reading staged OSDF data only.
- **D**: gives freshness/existence tracking but is a different component; note as future work in docs.

### 4.1 Decisions needed

- Overall direction for #16. **resolved**: A (agent recommendation, delegated by user 2026-12-11).
  - [x] **A (recommended)**: URL passthrough + explicit source→URL output-mapping resource.
  - [ ] **B**: URL passthrough + merge `htcondor_submit_transfer_output_remaps` into generated remaps.
  - [ ] **C**: URL passthrough for inputs only; defer outputs.
- Which URL schemes are recognised (only relevant to A/B/C). **resolved**: fixed allowlist (agent recommendation, delegated); list checked against EP plugins in §6.4.
  - [x] **Fixed allowlist (recommended)**: `osdf`, `pelican`, `stash`, `http`, `https`, `s3`, `gs`.
  - [ ] **Configurable**: executor setting `--htcondor-url-schemes` with the above as default.
  - [ ] **Any `scheme://`**: generic regex, no allowlist.
- Mapping resource format (A only); Snakemake 9.27 resource values must be str/int/float/Path (`snakemake/resources.py:496`), not dict. **resolved**: HTCondor remap syntax (agent recommendation, delegated).
  - [x] **HTCondor remap syntax (recommended)**: `"big.bin = osdf:///ns/big.bin; b.bin = osdf:///ns/b.bin"`.
  - [ ] **Comma-separated `src=url` pairs**.
- Mapping a source that is also a Snakemake-declared output (A only); it would never reach the AP, so Snakemake reports it missing.
  - [x] **Reject with `WorkflowError` (recommended)**: mapped sources must be transport-only (listed via `htcondor_transfer_output_files` or produced implicitly).
  - [ ] **Warn only**.
  - **resolved**: reject (user).
- Integration test scope.
  - [x] **Unit tests + emitted-ClassAd checks now; CHTC OSDF round-trip as a manual/documented check (recommended)**.
  - [ ] **Add a CI integration test** (needs OSDF credentials on the runner).
  - **resolved**: unit tests + manual CHTC check (user).

## 5. Proposed Architecture

URL-aware transfer lists: allowlisted URLs bypass filesystem handling for inputs, and a new resource maps worker-relative sources to URL destinations.

- **Inputs**: allowlisted `scheme://` entries are kept verbatim through `_add_file_if_transferable` (no `normpath`, shared-FS, absolute-path or existence checks); local paths are unchanged.
- **Outputs**: new resource `htcondor_transfer_output_urls = "src = url; src2 = url2"`.
  - Each `src` is added to `transfer_output_files` (if absent), and its remap becomes `src = url` instead of `src = <AP path>`.
  - Other outputs, including an AP-returned manifest, keep their filesystem remaps.
- **Validation** (`WorkflowError`, URL redacted): unknown scheme, `src` that is a URL/absolute/escapes the scratch dir, duplicate `src`, duplicate destination, `src` that is a Snakemake-declared output or log, and `,` `;` `"` or whitespace inside a URL or source.
- **Diagnostics**: URLs in logs and errors pass through `_redact_url` (drops `user:pass@` and `?query`/`#fragment`).
- **Submission**: unchanged path (`issue_credentials()` then `schedd.submit`); HTCondor picks the plugin from the intact scheme.
- **Scope boundary (docs)**: URL inputs/outputs are transport-only; Snakemake does not track their existence, freshness or deletion (needs a storage plugin, option D).

| area | current | proposed |
|---|---|---|
| module constants | none | `URL_TRANSFER_SCHEMES = ("osdf", "pelican", "stash", "http", "https", "s3", "gs")` |
| URL detection | none | `is_transfer_url(path) -> bool`: `^([A-Za-z][A-Za-z0-9+.-]*)://`; raises on a `scheme://` not in the allowlist |
| `_add_file_if_transferable` | `normpath` then dedup, shared-FS, abs-warn, exists check | URL branch after wildcard expansion: delimiter check, verbatim dedup, append; local branch unchanged |
| URL in `htcondor_transfer_output_files` | mangled into `osdf:/…` + bogus remap | `WorkflowError` pointing to `htcondor_transfer_output_urls` |
| output URL mapping | not possible (`htcondor_submit_transfer_output_remaps` skipped) | `_parse_output_url_map(spec, job) -> dict[src, url]`, wildcards expanded for individual jobs only (same rule as other transfer resources) |
| remap loop in `_get_files_for_transfer` | every output → `ap_output_destination` | mapped sources → `src = url`; others unchanged |
| directory markers | iterate declared `directory()` outputs | unchanged (mapped sources can never be declared outputs) |
| `htcondor_submit_*` rule (PR 51) | executor keys never overridden | unchanged |
| debug logs of transfer lists / submit dict | full values | URLs redacted |
| README | transfer resources section | add `htcondor_transfer_output_urls`, URL inputs, transport-vs-tracked note, example (OSDF object + AP manifest) |
| CHANGELOG | — | Unreleased → Features entry for #16 |
| tests | 307 unit tests, no URL coverage | parametrized cases in `tests/test_file_transfer.py` + emitted-ClassAd check via real `htcondor.Submit` |

- **Group jobs**: the resource is read at group level without wildcard expansion; a mapped `src` matching any member's declared output is rejected, which also covers cross-member collisions.
- **`preserve_relative_paths`**: HTCondor places URL inputs at their basename in scratch; document that rules must read the basename.
  - The `preserve_relative_paths=False` top-level split only touches `job.input`, which never holds URLs in this mode; leave it unchanged.

### 5.1 Decisions needed

No open decisions.

## 6. Implementation Plan

Phased steps on the existing issue branch `16-input-urls`, which was at the same commit as `main` when implementation began.

### 6.1 Code **complete**

Changes in `snakemake_executor_plugin_htcondor/__init__.py` only.

1. Add `URL_TRANSFER_SCHEMES`, `is_transfer_url`, and `_redact_url` beside `is_shared_fs` / `ap_output_destination`.
1. Add a URL branch to `_add_file_if_transferable` after wildcard expansion and before `normpath` (issue-reference comment `# #16`).
1. Reject URLs in `htcondor_transfer_output_files` (pass an `allow_url=False` flag from that call site).
1. Add `Executor._parse_output_url_map` and call it in `_get_files_for_transfer` after outputs are collected; check it against the declared outputs and logs (`all_output_paths`).
1. Switch the remap loop to use the mapped URL for mapped sources.
1. Redact URLs in the transfer-list debug logs (`_get_files_for_transfer`, `_get_exec_args_and_transfer_files` at `:1416-1422`, `run_job` at `:1537-1551`, `:1662`).

### 6.2 Unit tests **complete**

Extend `tests/test_file_transfer.py` (existing module) with parametrized `pytest.param(id=…)` cases.

1. URL inputs: mixed local + `osdf:///` inputs, duplicate URL, `https://…?sig=` kept verbatim; an unknown scheme is rejected.
1. Output mapping: OSDF object + AP manifest, two mapped outputs, relative subdir source; check the emitted remaps.
1. Rejections: duplicate `src`, duplicate destination, declared-output `src`, group member collision, malformed delimiter, URL in `htcondor_transfer_output_files`.
1. Emitted ClassAd: feed the lists into a real `htcondor.Submit` (local parse, as in probe C6) and check `transfer_input_files` / `transfer_output_remaps` keep `osdf:///`.
1. Redaction: a URL with userinfo or a query string never appears in a raised message.
1. No-URL regression: the existing suite stays green.

- Commands:
  ```bash
  conda run -n htcondor-plugin python -m pytest tests/test_file_transfer.py -q
  conda run -n htcondor-plugin python -m pytest tests/ -q
  PRE_COMMIT_HOME=$HOME/.cache/pre-commit-htcondor-plugin conda run -n htcondor-plugin pre-commit run --all-files
  ```
  - New tests follow project rules: two simple assertions each, parametrized, no new modules or monkeypatching.
  - Rejection cases assert `pytest.raises(WorkflowError)`.

The focused suite passed 91 tests and the full suite passed 334 tests.
The ClassAd checks used the installed HTCondor 24.12.24 bindings without a schedd.

### 6.3 Docs **complete**

README and CHANGELOG updates.

1. README: extend the footnote at `README.md:77` and the "Jobs Without Shared Filesystems" section with URL inputs, `htcondor_transfer_output_urls`, the basename note, and the transport-vs-tracked boundary.
1. CHANGELOG `Unreleased → Features`: one entry linking #16.
1. Rerun the probe and save the results to [probe_url_transfers.after.json](probe_url_transfers.after.json).

C1 preserves and deduplicates the input URL without a local-file warning.
C4 keeps the generated URL remap when a raw override is supplied.
C5 rejects a URL in the local output list and produces separate URL and AP remaps with the mapping resource.
C6 confirms both intact URL values in a locally generated ClassAd.

### 6.4 Manual CHTC check **complete**

Documented round trip on a CHTC AP (no CI test, per §4.1).

1. Confirm the allowlist schemes are advertised by EPs: `condor_status -af HasFileTransferPluginMethods | tr ',' '\n' | sort | uniq -c`.
1. Run a two-rule workflow with the editable branch: rule 1 writes 1 GiB `big.bin`, maps it to `osdf:///…` and returns `big.sha256` to the AP; rule 2 reads the URL input on another EP and verifies size and SHA-256.
1. Inspect the emitted ClassAds (`condor_q -l` / `condor_history -l`: `TransferInput`, `TransferOutputRemaps`).
1. Record the commands and results in `cefect/USFloods_inference` #357 `changes/work/357-staging/experiment.md` on ap2002 and link them here.

- **Status (2026-12-11)**: trial `r20261211T183124` ran via the `chtc-live-proof` skill in [cefect/snakemake-htcondor-proofs](https://github.com/cefect/snakemake-htcondor-proofs) (`proofs/16_osdf-url-transfers`, repo `2d78f9b`), executor `16-input-urls@4cb9be6`; recorded there and in `live_proof/` here, not in the #357 experiment log.
  - Step 1 **complete**: all 15,029 slots advertise `osdf`, `pelican`, `stash`, `http`, `https`, `s3`, `gs`.
  - Preflight: executor loaded from the trial checkout; dry run planned 1 write + 1 read.
  - Live writer 9508852 ClassAd: `TransferOutputRemaps` keeps `proof16-r20261211T183124.bin = osdf:///chtc/staging/s/sbryant8/test/proofs/proof16-r20261211T183124.bin`, manifest remapped to the AP; HTCondor added the `osdf` plugin requirement.
  - **Result: PASS** (controller 9508851, 4 min 20 s): writer 9508852 uploaded 1 GiB in 14 s; reader 9509117 downloaded in 16 s and passed SHA-256; repeat dry run reported nothing to do; all 7 `check.sh` checks PASS.
  - Gap: both workers ran on `e2561` (different slots), so a cross-EP download was not forced; #357 r06 already showed one across EPs with the prototype.
  - Evidence: [live_proof/r20261211T183124/](live_proof/r20261211T183124/); full logs on ap2002 under `snakemake-htcondor-proofs/runs/16_osdf-url-transfers/r20261211T183124/`.

### 6.5 Upstream

Optional follow-up after merge to our `main`.

1. Open a PR to `htcondor/snakemake-executor-plugin-htcondor` with the same change (additive; keeps the PR 51 rule).
