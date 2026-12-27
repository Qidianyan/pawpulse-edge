import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import release


def test_real_staging(tmp_path):
    commands = release.stage(tmp_path, "offline-review", "local-review", "main")
    assert commands["kaggle"][-1] == "--no-run"
    folder = tmp_path / "notebook"
    assert {p.name for p in folder.iterdir()} == {release.BOOK, "kernel-metadata.json"}
    m = json.loads((folder / "kernel-metadata.json").read_text())
    assert m["competition_sources"] == release.SOURCES
    assert not any(m[k] for k in ["enable_gpu", "enable_tpu", "enable_internet"])
    assert (folder / release.BOOK).read_bytes() == (
        release.M / release.BOOK
    ).read_bytes()
    root = tmp_path / "site"
    assert {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file()
    } == release.static_files()


def test_publish_failure_stops_next_target(tmp_path):
    commands = {
        "kaggle": ["kaggle", "kernels", "push"],
        "pages": ["wrangler", "pages", "deploy"],
    }
    calls = []

    def fixture(cmd, _folder):
        if "--help" in cmd:
            return "--no-run --branch --project-name"
        calls.append(cmd[0])
        return "Kernel push error"

    with pytest.raises(RuntimeError):
        release.publish(commands, "both", tmp_path, fixture)
    assert calls == ["kaggle"]


def test_no_publish_before_preflight(tmp_path):
    commands = {
        "kaggle": ["kaggle", "kernels", "push"],
        "pages": ["wrangler", "pages", "deploy"],
    }

    def fixture(cmd, _folder):
        assert "--help" in cmd
        return "--no-run"

    with pytest.raises(RuntimeError):
        release.publish(commands, "both", tmp_path, fixture)
    with pytest.raises(ValueError):
        release.target("../bad")


@pytest.mark.parametrize(
    "response",
    ["The following are not valid competition sources and could not be added", ""],
)
def test_release_response_contract(tmp_path, response):
    commands = {
        "kaggle": ["kaggle", "kernels", "push"],
        "pages": ["wrangler", "pages", "deploy"],
    }
    calls = []

    def fixture(cmd, _):
        if "--help" in cmd:
            return "--no-run --branch --project-name"
        calls.append(cmd[0])
        if cmd[0] == "kaggle":
            return response + " Kernel version 1 successfully saved without running."
        return "https://sample.pages.dev"

    release.publish(commands, "both", tmp_path, fixture, preflight=True)
    assert not calls
    if response:
        with pytest.raises(RuntimeError):
            release.publish(commands, "both", tmp_path, fixture)
        assert calls == ["kaggle"]
    else:
        release.publish(commands, "both", tmp_path, fixture)
        assert calls == ["kaggle", "wrangler"]
