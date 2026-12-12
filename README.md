# Snakemake executor plugin: HTCondor

A Snakemake executor plugin for submitting jobs with HTCondor.

The [HTCondor Software Suite (HTCSS)](https://htcondor.org/) is a software system that creates a High-Throughput Computing (HTC) environment. This environment might be a single cluster, a set of related clusters on a campus, cloud resources, or national or international federations of computers.

For the official documentation, visit [Snakemake plugin catalog](https://snakemake.github.io/snakemake-plugin-catalog/plugins/executor/htcondor.html).

# Plugin Configuration

## Basic

- This plugin currently supports job submission with a shared file system, with experimental support for pools without shared filesystems (such as the OSPool).
- Error messages, the output of stdout and log files are written to `htcondor-jobdir` (see in the usage section above).
- The job directive `threads` is used to set `request_cpu` command for HTCondor.
- For the job status, this plugin reports the values of the [job ClassAd Attribute](https://htcondor.readthedocs.io/en/latest/classad-attributes/job-classad-attributes.html) `JobStatus`.
- To determine whether a job was successful, this plugin relies on `htcondor.Schedd.history` (see [API reference](https://htcondor.readthedocs.io/en/latest/apis/python-bindings/api/htcondor.html)) and checks the values of the [job ClassAd Attribute](https://htcondor.readthedocs.io/en/latest/classad-attributes/job-classad-attributes.html) `ExitCode`.
- **HTCondor Resource Field Units**: Fields that accept size units (such as `request_memory` and `request_disk`) support suffixes K, M, G, or T (optionally followed by B). These units are based on powers of 1024, so each step is 1024 times larger than the previous one (e.g., 1K = 1024 bytes, 1M = 1024 × 1024 bytes, 1G = 1024 × 1024 × 1024 bytes).

The following [submit description file commands](https://htcondor.readthedocs.io/en/latest/man-pages/condor_submit.html) are supported (add them as user-defined resources):
| Basic                               | Matchmaking      | Matchmaking (GPU)         | Policy                     |
| ----------------------------------  | ---------------- | ------------------------- | -------------------------- |
| `getenv`                            | `rank`           | `request_gpus`            | `max_retries`              |
| `environment`                       | `request_disk`   | `require_gpus`            | `allowed_execute_duration` |
| `input`                             | `request_memory` | `gpus_minimum_capability` | `allowed_job_duration`     |
| `max_materialize`                   | `requirements`   | `gpus_minimum_memory`     | `retry_until`              |
| `max_idle`                          | `classad_<foo>`**| `gpus_minimum_runtime`    |                            |
| `job_wrapper`*                      |                  | `cuda_version`            |                            |
| `universe`                          |                  |                           |                            |
| `stream_output`***                  |                  |                           |                            |
| `stream_error`***                   |                  |                           |                            |
| `htcondor_transfer_input_files`**** |                  |                           |                            |
| `htcondor_transfer_output_files`****|                  |                           |                            |
| `htcondor_transfer_output_urls`**** |                  |                           |                            |

Additionally, the following **executor-specific resources** are available with explicit units (see [Resources with Explicit Units](#resources-with-explicit-units) below):
| Resource                      | Description                           | Equivalent HTCondor Command |
| ----------------------------- | ------------------------------------- | --------------------------- |
| `htcondor_request_mem_mb`     | Request memory in MB                  | `request_memory`            |
| `htcondor_request_disk_mb`    | Request disk in MB                    | `request_disk`              |
| `htcondor_gpus_min_mem_mb`    | GPU minimum memory in MB              | `gpus_minimum_memory`       |

\* A custom-defined `job_wrapper` resource will be used as the HTCondor executable for the job. It can be used for environment setup, but must pass all arguments to snakemake on the EP. For example, the following is a valid bash script wrapper:
```bash
#!/bin/bash

# Fail early if there's an issue
set -e

# When .cache files are created, they need to know where HOME is to write there.
# In this case, that should be the HTCondor scratch dir the job is executing in.
export HOME=$(pwd)

# Pass any arguments to Snakemake
snakemake "$@"
```

\*\* Custom ClassAds can be defined using the `classad_` prefix as a custom job resource. For example, to define the ClassAd `+MyClassAd`, define `classad_MyClassAd` in
the job's resources.

** The plugin also supports the `htcondor_submit_` resource prefix to pass
raw HTCondor submit attributes through to the submit description (set per-rule
in the `Snakefile` or in a profile). For example:
- `htcondor_submit_output_destination` -> `output_destination`
- `htcondor_submit_MY__SendCredential` -> `MY.SendCredential` (use double underscore to represent `.`)

Behavior mirrors `classad_`: string values are quoted; non-string values (ints, bools) are passed through unchanged. Use only strings, ints, or bools.

If you define `htcondor_submit_<name>` where `<name>` corresponds to any of the supported fields listed in the tables above, that `htcondor_submit_` entry will be ignored.
In those cases, set the resource directly (for example `request_memory` or `htcondor_transfer_input_files`) instead of using `htcondor_submit_*`.

\*\*\* `stream_output` and `stream_error` are for testing or debugging one or two jobs **at a time**. Do **not** use for many simultaneous jobs!
Streaming the job's standard out and standard error may be useful to monitor a job's progress while it runs on the execution point.
However, **be aware** that for high-concurrency/high-throughput workflows, this streaming can be very costly and may be detrimental not only to your own jobs, but to the entire shared computing resource.
Misusing these attributes is a good way to catch your system administrator's attention and have your HTCondor access blocked!
If you feel the need to stream standard out and standard error to monitor jobs for potential bugs, do this only on a small testing subset of your final workflow and _not_ on large runs.

\*\*\*\* Additional input or output files for transfer can be specified using `htcondor_transfer_input_files` and `htcondor_transfer_output_files` resources.
These are useful for transferring files that aren't part of the rule's `input:`/`output:` directives (e.g., helper scripts, configuration files, logs, intermediate results).
Supports both string (comma-separated) and list formats. Wildcards (e.g., `{sample}`) are expanded for individual jobs, but **not** for grouped jobs since the resources are defined at the group level.
Files on shared filesystem prefixes are automatically excluded from transfer.
`htcondor_transfer_input_files` also accepts supported transfer URLs.
Use `htcondor_transfer_output_urls` to map worker-relative files to URL destinations with a semicolon-separated string of `source = URL` pairs.
See [URL transfers](#url-transfers) for syntax, validation, and Snakemake tracking behavior.

With `--shared-fs-usage none`, worker Snakemake runs with `--notemp` so all declared outputs remain available for transfer and AP validation, including unused and group-internal temporary outputs.
The AP retains normal `temp()` cleanup after the last consumer finishes; passing `--notemp` to the AP retains temporary outputs there too.
This compatibility strategy adds transfer and disk overhead for temporary outputs that would otherwise be deleted on the worker.
Shared-filesystem execution keeps its existing worker cleanup behavior.

Example usage:
```python
rule process:
    input: "data/{sample}.txt"
    output: "results/{sample}.out"
    resources:
        htcondor_transfer_input_files="scripts/helpers.py,config/params.yaml",
        htcondor_transfer_output_files="logs/{sample}.log"
    script: "scripts/process.py"
```

## Resources with Explicit Units

Snakemake's [rule grouping](https://snakemake.readthedocs.io/en/stable/snakefiles/rules.html#group-jobs) feature allows multiple rules to be bundled and submitted as a single job.
However, when rules are grouped, Snakemake requires that **string resources have identical values** across all grouped rules, while **numeric resources can be aggregated**.

This creates a problem with HTCondor's `request_memory` and `request_disk` parameters, which are typically specified as strings like `"8GB"` or `"16GB"`.
If you try to group rules with different memory or disk requirements, Snakemake will raise an error because the string values don't match.

The executor-specific resources solve this by accepting **numeric values in MB** that can be aggregated for grouped jobs:

| Resource                      | Input Unit | Output to HTCondor | Notes                                   |
| ----------------------------- | ---------- | ------------------ | --------------------------------------- |
| `htcondor_request_mem_mb`     | MB         | `request_memory`   | Formatted as "8GB" or "512MB"           |
| `htcondor_request_disk_mb`    | MB         | `request_disk`     | Converted to KB for HTCondor's default  |
| `htcondor_gpus_min_mem_mb`    | MB         | `gpus_minimum_memory` | Formatted as "8GB" or "512MB"        |

### How Snakemake Aggregates Grouped Resources

When Snakemake calculates resources for a group job, it:
1. Determines which jobs run in **parallel** (same layer) vs in **series** (different layers)
2. **Sums** resources across jobs that run in parallel within each layer
3. Takes the **max** across all sequential layers

For a **linear chain** (A → B → C, all in series), this is simply `max(A, B, C)`.
For a **fan-out** pattern where jobs run in parallel, those parallel resources are summed first.

See the [Snakemake documentation on Resources and Group Jobs](https://snakemake.readthedocs.io/en/stable/snakefiles/rules.html#resources-and-group-jobs) for more details.

### Linear Chain Example (Series Execution)

In a **linear chain**, rules depend on each other's outputs, forcing them to run sequentially:

```python
# Linear chain: step_one → step_two (dependency creates serial execution)
rule step_one:
    input: "data/{sample}.txt"
    output: "intermediate/{sample}.tmp"  # This output becomes step_two's input ← KEY!
    group: "my_group"
    resources:
        htcondor_request_mem_mb=4096,    # 4GB
        htcondor_request_disk_mb=8192    # 8GB
    shell: "process_step1 {input} > {output}"

rule step_two:
    input: "intermediate/{sample}.tmp"   # Depends on step_one's output ← KEY!
    output: "results/{sample}.out"
    group: "my_group"
    resources:
        htcondor_request_mem_mb=8192,    # 8GB
        htcondor_request_disk_mb=4096    # 4GB
    shell: "process_step2 {input} > {output}"
```

**Why this is a linear chain:** `step_two` requires `step_one`'s output, so they **must** run one after another (in series). Snakemake detects this dependency automatically from the input/output declarations.

When these rules are grouped as a linear chain (running in series), Snakemake takes the **max**:
- Memory: max(4096, 8192) = 8192 MB → HTCondor receives `request_memory = "8GB"`
- Disk: max(8192, 4096) = 8192 MB → HTCondor receives `request_disk = "8388608"` (in KB)

### Fan-Out Example (Parallel Jobs)

For workflows with **fan-out patterns** where multiple rules share the same input but produce different outputs, those rules can run **in parallel**:

```python
# Layer 1: Single job
rule prepare:
    input: "data/raw.txt"
    output: "data/prepared.txt"  # This output is shared by all analyze_* rules ← KEY!
    group: "my_group"
    resources:
        htcondor_request_mem_mb=2048,    # 2GB
        htcondor_request_disk_mb=4096    # 4GB
    shell: "prepare_data {input} > {output}"

# Layer 2: Three jobs run in PARALLEL
rule analyze_part_a:
    input: "data/prepared.txt"   # Same input ← KEY!
    output: "results/part_a.txt"  # Different output ← KEY!
    group: "my_group"
    resources:
        htcondor_request_mem_mb=4096,    # 4GB each
        htcondor_request_disk_mb=2048    # 2GB each
    shell: "analyze_a {input} > {output}"

rule analyze_part_b:
    input: "data/prepared.txt"   # Same input ← KEY!
    output: "results/part_b.txt"  # Different output ← KEY!
    group: "my_group"
    resources:
        htcondor_request_mem_mb=4096,    # 4GB each
        htcondor_request_disk_mb=2048    # 2GB each
    shell: "analyze_b {input} > {output}"

rule analyze_part_c:
    input: "data/prepared.txt"   # Same input ← KEY!
    output: "results/part_c.txt"  # Different output ← KEY!
    group: "my_group"
    resources:
        htcondor_request_mem_mb=4096,    # 4GB each
        htcondor_request_disk_mb=2048    # 2GB each
    shell: "analyze_c {input} > {output}"

# Layer 3: Combine results
rule combine:
    input: "results/part_a.txt", "results/part_b.txt", "results/part_c.txt"
    output: "final_results.txt"
    group: "my_group"
    resources:
        htcondor_request_mem_mb=2048,    # 2GB
        htcondor_request_disk_mb=4096    # 4GB
    shell: "combine_results {input} > {output}"
```

**Why this creates parallel execution:** All three `analyze_*` rules take the **same input** (`data/prepared.txt`) but produce **different outputs**. Since they don't depend on each other (no rule needs another's output), Snakemake can run them simultaneously in parallel.

**The critical difference from the linear chain:**
- **Linear chain**: Rule A's output → Rule B's input (dependency = **series**)
- **Fan-out**: Multiple rules with same input, different outputs (no interdependency = **parallel**)

For this fan-out workflow, Snakemake calculates resources by layer:

- **Layer 1** (`prepare`): 2048 MB memory, 4096 MB disk
- **Layer 2** (`analyze_part_a/b/c` in parallel): **sum** the three parallel jobs = 12288 MB memory, 6144 MB disk
- **Layer 3** (`combine`): 2048 MB memory, 4096 MB disk

Then takes **max** across all layers:
- Memory: max(2048, 12288, 2048) = **12288 MB → `request_memory = "12GB"`**
- Disk: max(4096, 6144, 4096) = **6144 MB → `request_disk = "6291456"` (in KB)**

**Key Insight:** The parallel layer determines the total resource needs, not the individual jobs. If any parallel layer needs significant resources, the entire grouped job must request enough to handle that layer running simultaneously.

### Precedence

If both the explicit unit resource and the standard HTCondor resource are specified for the same job, the explicit unit resource takes precedence:

```python
rule example:
    resources:
        request_memory="4GB",              # This will be ignored
        htcondor_request_mem_mb=8192       # This takes precedence (8GB)
```

When this happens, the executor logs a warning to alert you that both resources are set and which one is being used.

## Workflow Modularization and Checkpoints

The executor supports Snakemake modules, `include:` statements, and checkpoints.

With `--shared-fs-usage none`, each remote job reparses the workflow on its Execution Point.
The executor therefore recursively discovers and transfers the main Snakefile, native module Snakefiles, and statically quoted include files such as `include: "rules/common.smk"`.
Workflow source files under an `--htcondor-shared-fs-prefixes` path remain on the shared filesystem and are not transferred.
Computed module or include paths, such as `include: config["rules"]`, are not currently discovered automatically and should be supplied through `htcondor_transfer_input_files`.

Checkpoints require no executor-specific configuration.
After a checkpoint finishes, Snakemake updates the DAG and the executor submits the newly discovered jobs normally.
This behavior has been integration-tested without a shared filesystem by running a remote checkpoint, discovering two outputs at runtime, executing the resulting jobs on HTCondor Execution Points, and returning their outputs to the Access Point.

## Jobs Without Shared Filesystems

Support for jobs without a shared filesystem is preliminary and experimental.

As such, it currently imposes limitations on the structure of your data on the Access Point (AP), as well as the use of a job wrapper (you can use the previous example).
It is also highly recommended that you use containers to bring a runtime execution environment along with the job, which at a minimum must contain Python and Snakemake.

To run a workflow across Execution Points (EPs) that don't share a filesystem, modify the snakemake invocation with `--shared-fs-usage none`:
```bash
snakemake --executor htcondor --shared-fs-usage none
```
Doing so will invoke the HTCondor file transfer mechanism to move files from the AP to the EPs responsible for running each job.

It is highly recommended that you use containers to bring a runtime execution environment along with the job, which at a minimum must contain Python and Snakemake.

There is currently a limitation that files being transferred (e.g. Snakefile, config files, input data) must have the same scope on both the AP/EP, and in
any Snakefile/Config file declarations. That is, if your configuration yaml file specifies an input directory called `my_data/`, the directory must be at
the same location the job is submitted from, and it must arrive at the EP as `my_data/`. Because of this, a configured input directory like `../../my_data/`
cannot work, because Snakemake at the EP will attempt to find `../../my_data` on its own filesystem where the directory will have been flattened to
`my_data/`.

### URL Transfers

With `--shared-fs-usage none`, include URLs in `htcondor_transfer_input_files` alongside any additional local input files.
HTCondor places a downloaded URL input in the worker scratch directory under its basename, so use that filename in the rule.
Use `htcondor_transfer_output_urls` to send scratch files to specific URL destinations.
Each mapping adds its source to the output transfer list and sends that file to the specified destination.
The rule's declared outputs and logs still return to the Access Point.

The executor accepts `osdf://`, `pelican://`, `stash://`, `http://`, `https://`, `s3://`, and `gs://`.
The HTCondor pool must have a file transfer plugin that supports the scheme and transfer direction ([HTCondor URL transfers](https://htcondor.readthedocs.io/en/24.x/users-manual/file-transfer.html#file-transfer-using-a-url)).
Mapping sources must be worker-relative file paths inside the scratch directory.
Each source and destination must be unique, and sources must be separate from declared outputs and logs, including those of other rules in a job group.
Keep whitespace, commas, semicolons, double quotes, and backslashes out of each source and URL, and percent-encode reserved characters when needed inside URLs.
The executor expands wildcards for individual jobs and reads group resources as supplied.

For example, this rule reads `seed.bin` from the downloaded input, uploads `big.bin`, and returns the checksum to the Access Point.

```python
rule copy_to_osdf:
    output: "results/big.sha256"
    resources:
        htcondor_transfer_input_files="osdf:///namespace/project/seed.bin",
        htcondor_transfer_output_urls="big.bin = osdf:///namespace/project/big.bin"
    shell:
        "mkdir -p results && cp seed.bin big.bin && sha256sum big.bin > {output:q}"
```

These URLs are transport resources.
Snakemake tracks the declared checksum and leaves remote object existence, freshness, and deletion to storage outside the workflow.

### Partially Shared Filesystems

**Warning**: Before using partially shared filesystems, check with your HTCondor pool administrator about any limitations or constraints on the shared filesystem. Common considerations include:
- Maximum number of files that can be stored
- File access patterns (direct reads/writes vs. restricted access)
- Storage quotas and retention policies
- Performance characteristics and I/O limitations
- Compatibility with your Snakemake workflow patterns

In some computing environments, the Access Point and Execution Points may share certain filesystem paths (e.g., `/staging`) while other paths are local to each machine.
The executor can be configured to recognize these shared paths and avoid transferring files that are already accessible on both the AP and EPs.

To configure shared filesystem prefixes, use the `--htcondor-shared-fs-prefixes` command-line option or the `htcondor-shared-fs-prefixes` setting in your executor profile:

```bash
snakemake --executor htcondor --shared-fs-usage none --htcondor-shared-fs-prefixes "/staging,/shared"
```

Or in your profile configuration:

```yaml
executor: htcondor
shared-fs-usage: none
htcondor-shared-fs-prefixes: "/staging,/shared"
```

When prefixes are provided to `--htcondor-shared-fs-prefixes`, any input/output files under those paths will **not** be transferred by HTCondor, because the executor assumes these paths are accessible at both the AP and the EP.
All files not found under these paths will be transferred by HTCondor as usual.

**Example use case:**
If your computing environment has `/staging` mounted on both AP and EPs, but your Snakefile and local input files are in `/home/user/workflow`:
- Set `--htcondor-shared-fs-prefixes "/staging"`
- Files in `/staging/data/` won't be transferred (already accessible)
- Files in `input/` or `/home/user/` will be transferred to EPs

**Important notes:**
- Shared filesystem prefixes are only relevant when using `--shared-fs-usage none`
- Multiple prefixes can be specified as a comma-separated list
- Prefixes should be absolute paths

### Stale `directory()` Completion Markers

When an existing `directory()` output is returned to the AP, HTCondor can leave the AP's empty `.snakemake_timestamp` marker with its old mtime, so unchanged jobs rebuild on the next run.
The opt-in `--htcondor-prepare-empty-directory-markers` flag (profile: `htcondor-prepare-empty-directory-markers: true`) works around this.
Immediately before each submission, it writes one byte into each existing empty marker of the job's returned directory outputs, restoring the marker's exact timestamps, so the returned empty marker truncates it and refreshes its mtime.
Missing, symlinked, nonregular, nonempty, hard-linked or foreign-owned markers are left untouched, and nothing is created.
The flag has no effect with a shared filesystem.

### Example of Non Shared Filesystem Usage

Given a directory structure on the AP such as:
```
.
└── MyHTCondorWorkflow/
    ├── Snakefile
    ├── my_config.yaml
    ├── runtime_container.sif
    ├── wrapper.sh
    ├── my_input/
    │   ├── file1.txt
    │   └── file2.txt
    ├── my_profile/
    │   └── config.yaml
    └── logs/
```

with `wrapper.sh` as:
```bash
#!/bin/bash
set -e
export HOME=$(pwd)
snakemake "$@"
```
and where `runtime_container.sif` is an apptainer image containing Snakemake and any additional software needed by your job, you can setup
`profile/config.yaml` with something like:
```yaml
# Run at most 30 concurrent jobs
jobs: 30
executor: htcondor
configfile: my_config.yaml
shared-fs-usage: none
htcondor-jobdir: /path/to/MyHTCondorWorkflow/logs
default-resources:
  job_wrapper: "wrapper.sh"
  container_image: "runtime_container.sif"
  universe: "container"
  request_disk: "16GB"
  request_memory: "8GB"
```

Now, if `my_config.yaml` declares `my_input/` as its input data, then the following snakemake command should start the workflow from the AP,
sending each job to a remote EP:
```bash
snakemake --profile my_profile
```
with HTCondor job logs being placed in `MyHTCondorWorkflow/logs/`

Note that exiting the terminal running the Snakemake workflow will currently abort all jobs.

### Example with Partially Shared Filesystem

If your HTCondor cluster/environment has a partially shared filesystem mounted between the AP and EPs, but your workflow directory is local to the AP:

**Directory structure:**
```
/home/user/MyHTCondorWorkflow/    # Local to AP
    ├── Snakefile
    ├── my_config.yaml
    ├── runtime_container.sif
    ├── wrapper.sh
    ├── local_input/
    │   └── input-file1.txt
    └── my_profile/
        └── config.yaml

/staging/shared_data/             # Shared between AP and EPs
    └── input-file2.txt
```

Configure `my_profile/config.yaml` as:

```yaml
jobs: 30
executor: htcondor
configfile: my_config.yaml
shared-fs-usage: none
htcondor-jobdir: logs
htcondor-shared-fs-prefixes: "/staging"
default-resources:
  job_wrapper: "wrapper.sh"
  container_image: "runtime_container.sif"
  universe: "container"
  request_disk: "16GB"
  request_memory: "8GB"
```

In this setup:
- Files in `local_input/` (e.g., `input-file1.txt`) will be transferred by HTCondor
- Files in `/staging/shared_data/` (e.g., `input-file2.txt`) will be accessed directly without transfer
- The Snakefile and config files will be transferred
- Output files written to local paths (e.g., `output/`) will be transferred back
- Output files written to `/staging/results/` will be written directly without transfer back
