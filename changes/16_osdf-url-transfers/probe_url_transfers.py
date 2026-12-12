"""Probe for issue #16: how the current checkout handles OSDF URLs in transfer resources.

Drives the real Executor._get_files_for_transfer / run_job code using the
existing tests/conftest.py mock helpers (no live schedd needed).

usage (project root, htcondor-plugin env):
    python changes/16_osdf-url-transfers/probe_url_transfers.py
"""

import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock

import htcondor
from snakemake_interface_common.exceptions import WorkflowError

# reuse the project's test helpers
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from conftest import (  # noqa: E402
    create_mock_executor,
    create_mock_individual_job,
    create_mock_submit_executor,
    mock_htcondor_submission,
)

URL_IN = "osdf:///ospool/ap40/data/user/proj/big.bin"
URL_OUT = "osdf:///ospool/ap40/data/user/proj/out/big.bin"


def _warnings(executor):
    # collect logger.warning messages emitted during the call
    return [str(c.args[0]) for c in executor.logger.warning.call_args_list]


def probe_input_url():
    """C1/C2: URL in htcondor_transfer_input_files."""
    executor = create_mock_executor()
    job = create_mock_individual_job(
        input_files=["data/local.txt"],
        output_files=["results/manifest.sha256"],
        htcondor_transfer_input_files=[URL_IN, URL_IN],
    )
    inputs, _, _ = executor._get_files_for_transfer(job)
    return {
        "resource_value": URL_IN,
        "transfer_input_files": inputs,
        "url_preserved": URL_IN in inputs,
        "warnings": _warnings(executor),
    }


def probe_output_url():
    """C5: reject a URL in the local output list, then use the mapping resource."""
    executor = create_mock_executor()
    job = create_mock_individual_job(
        output_files=["results/manifest.sha256"],
        htcondor_transfer_output_files=[URL_OUT],
    )
    try:
        executor._get_files_for_transfer(job)
    except WorkflowError as error:
        rejection = str(error)
    else:
        raise AssertionError("Expected a WorkflowError for the URL in the output list")

    job.resources = {"htcondor_transfer_output_urls": f"big.bin = {URL_OUT}"}
    _, outputs, remaps = executor._get_files_for_transfer(job)
    return {
        "url_in_output_list_error": rejection,
        "transfer_output_files": outputs,
        "transfer_output_remaps": remaps,
    }


def probe_remap_override(tmp_path):
    """C4: htcondor_submit_transfer_output_remaps cannot replace the generated remap."""
    transfer_executor = create_mock_executor()
    transfer_job = create_mock_individual_job(
        output_files=["results/manifest.sha256"],
    )
    transfer_job.resources = {"htcondor_transfer_output_urls": f"big.bin = {URL_OUT}"}
    transfer_files = transfer_executor._get_files_for_transfer(transfer_job)

    executor = create_mock_submit_executor(tmp_path)
    executor._get_exec_args_and_transfer_files.return_value = (
        "python",
        "-m snakemake --cores 1",
        *transfer_files,
    )
    requested = "big.bin = osdf:///ospool/ap40/data/user/proj/override/big.bin"
    captured = {}
    with mock_htcondor_submission(captured):
        job = Mock()
        job.name = "rule_x"
        job.jobid = 1
        job.threads = 1
        job.resources = {
            "htcondor_submit_transfer_output_remaps": requested,
        }
        executor.run_job(job)
    skipped = [
        str(c.args[0])
        for c in executor.logger.debug.call_args_list
        if "Skipping htcondor_submit_" in str(c.args[0])
    ]
    return {
        "requested": requested,
        "emitted_transfer_output_remaps": captured.get("transfer_output_remaps"),
        "mapped_url_in_emitted": URL_OUT in captured["transfer_output_remaps"],
        "override_in_emitted": requested in captured["transfer_output_remaps"],
        "skip_logs": skipped,
    }


def probe_submit_parse():
    """C6: the htcondor bindings accept intact URLs (no schedd contact)."""
    sub = htcondor.Submit(
        {
            "executable": "/bin/true",
            "should_transfer_files": "YES",
            "when_to_transfer_output": "ON_EXIT",
            "transfer_input_files": f"Snakefile, {URL_IN}",
            "transfer_output_files": "results/manifest.sha256, big.bin",
            "transfer_output_remaps": f'"big.bin = {URL_OUT}; results/manifest.sha256 = /w/results/manifest.sha256"',
        }
    )
    ad = next(iter(sub.jobs(owner="test")))
    return {
        key: ad[key]
        for key in ("TransferInput", "TransferOutput", "TransferOutputRemaps")
    }


def main_probe():
    with tempfile.TemporaryDirectory(prefix="probe16_") as tmp:
        results = {
            "versions": {"htcondor": htcondor.__version__},
            "C1_C2_input_url": probe_input_url(),
            "C5_output_url": probe_output_url(),
            "C4_remap_override": probe_remap_override(Path(tmp)),
            "C6_submit_parse": probe_submit_parse(),
        }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main_probe()
