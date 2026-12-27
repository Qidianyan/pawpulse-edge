"""Offline by default. Send only the verified notebook and static output on request."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from package_release import ROOT, M, check_public, digest, static_files

BOOK = "pawpulse_edge_ml_pipeline.ipynb"
SLUG = "pawpulse-edge"
SOURCES = ["petfinder-adoption-prediction", "petfinder-pawpularity-score"]


def target(value):
    if not re.fullmatch("[a-z0-9][a-z0-9-]{0,62}", value):
        raise ValueError("Invalid destination slug")
    return value


def stage(directory, owner, project, branch):
    kernel, site = directory / "notebook", directory / "site"
    kernel.mkdir()
    site.mkdir()
    meta = {
        "id": target(owner) + "/" + SLUG,
        "title": "PawPulse Edge",
        "language": "python",
        "kernel_type": "notebook",
        "code_file": BOOK,
        "is_private": False,
        "enable_gpu": False,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": [],
        "competition_sources": SOURCES,
        "kernel_sources": [],
        "model_sources": [],
    }
    files = {
        BOOK: (M / BOOK).read_bytes(),
        "kernel-metadata.json": json.dumps(meta, indent=2).encode(),
    }
    assets = static_files()
    for dest, entries in ((kernel, files), (site, assets)):
        check_public(entries)
        for name, body in entries.items():
            path = dest / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(body)
            if path.read_bytes() != body:
                raise ValueError("Staging mismatch")
    return {
        "kaggle": ["kaggle", "kernels", "push", "-p", str(kernel), "--no-run"],
        "pages": [
            "wrangler",
            "pages",
            "deploy",
            str(site),
            "--project-name",
            target(project),
            "--branch",
            target(branch),
        ],
    }


def invoke(command, folder):
    # Avoid disclosing account details or CLI diagnostics in shared logs.
    if not shutil.which(command[0]):
        fallback = {
            "kaggle": ["uvx", "--from", "kaggle==2.2.6", "kaggle"],
            "wrangler": ["npx", "--yes", "--package=wrangler@4.177.0", "wrangler"],
        }[command[0]]
        if not shutil.which(fallback[0]):
            raise RuntimeError("Missing release CLI and package runner")
        command = [*fallback, *command[1:]]
    result = subprocess.run(
        command,
        cwd=folder,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env={
            **os.environ,
            "UV_CONCURRENT_BUILDS": "1",
            "UV_CONCURRENT_INSTALLS": "1",
            "UV_CONCURRENT_DOWNLOADS": "1",
            "UV_THREADPOOL_SIZE": "1",
            "GOMAXPROCS": "1",
            "RAYON_NUM_THREADS": "1",
            "WRANGLER_SEND_METRICS": "false",
            "CI": "true",
        },
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            "CLI failed. Check provider state privately before retrying."
        )
    return result.stdout + "\n" + result.stderr


def publish(commands, which, folder, runner=invoke, *, preflight=False):
    selected = list(commands) if which == "both" else [which]
    for key in selected:
        command = commands[key]
        help_text = runner([*command[:3], "--help"], folder)
        options = ["--no-run"] if key == "kaggle" else ["--project-name", "--branch"]
        if not all(x in help_text for x in options):
            raise RuntimeError("Upgrade the release CLI before publishing")
    if preflight:
        print("Both CLI option checks passed. Nothing sent.")
        return
    for key in selected:
        print("Sending", key, flush=True)
        out = runner(commands[key], folder)
        if key == "kaggle":
            if (
                "successfully saved without running" not in out
                or "not valid" in out
                or "could not be added" in out
            ):
                raise RuntimeError(
                    "Check remote notebook version and inputs before retrying"
                )
            print(
                "Kaggle CLI acknowledged Quick Save. No kernel requested.", flush=True
            )
        else:
            if not re.search(r"https://[a-z0-9.-]+\.pages\.dev\b", out):
                raise RuntimeError("Check Pages deployment status before retrying")
            print(
                "Pages CLI returned a deployment URL. Verify the production site separately."
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check-tools", action="store_true", help="Check CLI options without uploading"
    )
    mode.add_argument(
        "--publish",
        choices=["kaggle", "pages", "both"],
        help="Public release to the specified services",
    )
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run Python without optimisation")
    owner = os.getenv("PAWPULSE_OWNER")
    project = os.getenv("PAWPULSE_PAGES")
    branch = os.getenv("PAWPULSE_BRANCH", "main")
    if args.publish in ("both", "kaggle") and not owner:
        parser.error("Set PAWPULSE_OWNER")
    if args.publish in ("both", "pages") and not project:
        parser.error("Set PAWPULSE_PAGES")
    subprocess.run([sys.executable, "code/ml/verify.py"], cwd=ROOT, check=True)
    sums = M / "SHA256SUMS"
    if sums.exists():
        expected = {
            n: h
            for h, n in (line.split("  ", 1) for line in sums.read_text().splitlines())
        }
        for p in [M / BOOK, M / "benchmark.json", ROOT / "code/web/src/weights.json"]:
            if digest(p.read_bytes()) != expected.get(p.relative_to(ROOT).as_posix()):
                raise ValueError("Unreviewed artifact")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        commands = stage(folder, owner or "offline-review", project or SLUG, branch)
        if args.check_tools:
            publish(commands, "both", folder, preflight=True)
            return
        if not args.publish:
            print(
                "Offline staging verified. No upload. CLI availability",
                {k: bool(shutil.which(v[0])) for k, v in commands.items()},
            )
            return
        publish(commands, args.publish, folder)


if __name__ == "__main__":
    main()
