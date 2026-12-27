"""Build deterministic local ZIPs from an explicit list. Verify a full readback."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
M = ROOT / "materials"
CODE = ROOT / "code"
WEB = CODE / "web"
DIST = WEB / "dist"


def digest(data):
    return sha256(data).hexdigest()


def check_public(entries):
    """Enforce the release path policy even when training inputs aren't present."""
    for name, body in entries.items():
        parts = Path(name.lower()).parts
        if (
            Path(name).is_absolute()
            or set(parts)
            & {"..", "data", "research", "official_kaggle", ".git", "node_modules"}
            or name.lower().endswith(
                (
                    ".jpg",
                    ".jpeg",
                    ".csv",
                    ".zip",
                    ".parquet",
                    ".tsv",
                    ".gz",
                    ".xlsx",
                    ".tar",
                )
            )
        ):
            raise ValueError("Private data or nested archive in release")
        if any(
            header.replace(b"|", b",") in body
            for header in [
                b"RescuerID|VideoAmt",
                b"Id|Subject Focus|Eyes|Face",
                b"BreedID|Type|BreedName",
                b"StateID|StateName",
                b"ColorID|ColorName",
            ]
        ):
            raise ValueError("Raw table in release")
    private = ROOT / "data/official_kaggle"
    if not private.exists():
        return
    import csv
    import re

    ids = set()
    fragments = set()
    fingerprints = set()
    files = list(private.rglob("*.csv"))
    sizes = {len(blob) for blob in entries.values()}
    for path in private.rglob("*.jpg"):
        if path.stat().st_size in sizes:
            fingerprints.add(digest(path.read_bytes()))
    for path in files:
        fingerprints.add(digest(path.read_bytes()))
        with path.open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                for key in ("PetID", "RescuerID", "Id"):
                    if row.get(key):
                        ids.add(row[key].encode())
                desc = (row.get("Description") or "").strip()
                if len(desc) >= 64:
                    fragments.add(desc[:64].encode())
    if any(digest(body) in fingerprints for body in entries.values()):
        raise ValueError("Identical input detected")
    content = b"\n".join(
        data
        for key, data in entries.items()
        if not key.lower().endswith((".mp4", ".webp", ".png", ".woff2"))
    )
    if ids.intersection(
        re.findall(rb"(?<![a-f0-9])(?:[a-f0-9]{9}|[a-f0-9]{32})(?![a-f0-9])", content)
    ):
        raise ValueError("Training identifier in release")
    if any(f in content for f in fragments):
        raise ValueError("Description fragment in release")
    print(
        "Local data checks passed",
        len(files),
        "files",
        len(ids),
        "unique IDs",
        len(fragments),
        "long description prefixes",
    )


def source_files():
    entries = {
        "README.md": b"# PawPulse Edge\n\n[Start and reproduce](code/README.md) | [Validation](materials/Validation.md) | [Notebook](materials/pawpulse_edge_ml_pipeline.ipynb)\n",
        "LICENSE": (CODE / "LICENSE").read_bytes(),
    }
    files = [ROOT / ".gitignore"] + [
        CODE / x
        for x in (
            "README.md",
            ".gitignore",
            "LICENSE",
            "package_release.py",
            "release.py",
        )
    ]
    files += [
        CODE / "ml" / x
        for x in (
            "train.py",
            "pipeline.py",
            "notebook.py",
            "verify.py",
            "test_pipeline.py",
            "test_release.py",
            "stress.py",
            "PREREG.md",
            "requirements.txt",
        )
    ]
    files += [
        WEB / x
        for x in (
            "package.json",
            "package-lock.json",
            "index.html",
            "tsconfig.json",
            "vite.config.ts",
            "sw-template.js",
            "offline.py",
            "photo_check.py",
            "benchmark.py",
            "corpus_check.py",
            "harness.py",
            "interaction.py",
            "journey.py",
            "webkit_check.py",
            "walkthrough.py",
        )
    ]
    files += [
        WEB / "src" / x
        for x in (
            "engine.ts",
            "vision.ts",
            "bench-entry.ts",
            "Coach.tsx",
            "SharePoster.tsx",
            "lang.ts",
            "ms.json",
            "engine.test.ts",
            "main.tsx",
            "Campaign.tsx",
            "style.css",
            "weights.json",
            "metrics.json",
            "parity.json",
        )
    ]
    files += [
        WEB / "public" / x
        for x in (
            "manifest.webmanifest",
            "paw192.png",
            "paw512.png",
            "NOTICE.txt",
            "kopi.webp",
            "luna.webp",
            "milo.webp",
            "maple.webp",
        )
    ]
    files += [
        M / x
        for x in (
            "Kaggle_Writeup_Draft.md",
            "Validation.md",
            "pawpulse_edge_ml_pipeline.ipynb",
            "benchmark.json",
            "corpus-check.json",
            "sensitivity.json",
            "browser-checks.json",
            "interaction.json",
            "offline-qa.json",
            "photo-check.json",
            "Studio-MS-390.png",
            "Studio-MS-1440.png",
            "PawPulse-WhatsApp.png",
            "PawPulse-Story.png",
            "PawPulse-Print.png",
            "PawPulse-walkthrough.mp4",
            "PawPulse-walkthrough.srt",
            "Demo_Video_Script_Under3Min.md",
        )
    ]
    if (M / "webkit.json").exists():
        files.append(M / "webkit.json")
    files += sorted((M / "gallery").glob("[0-9][0-9]-*.png"))
    assert len(list((M / "gallery").glob("*.png"))) == 8
    for path in files:
        assert path.is_file() and not path.is_symlink()
        entries[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    return entries


def static_files():
    if any(p.is_symlink() for p in DIST.rglob("*")):
        raise ValueError("Symlink in static build")
    entries = {
        p.relative_to(DIST).as_posix(): p.read_bytes()
        for p in DIST.rglob("*")
        if p.is_file()
    }
    assert "index.html" in entries and "NOTICE.txt" in entries
    assert {k: digest(v) for k, v in entries.items()} == json.loads(
        (M / "benchmark.json").read_text()
    )["dist"]
    return entries


def verify(path, entries):
    check_public(entries)
    with ZipFile(path) as archive:
        assert len(archive.namelist()) == len(entries)
        assert set(archive.namelist()) == set(entries)
        assert archive.testzip() is None
        for name, data in entries.items():
            assert archive.read(name) == data, name
    print(path.name, len(entries), "members verified")


def package(target, entries):
    check_public(entries)
    with TemporaryDirectory(dir=M) as tmp:
        path = Path(tmp) / target.name
        with ZipFile(path, "w") as archive:
            for name, data in sorted(entries.items()):
                info = ZipInfo(name)
                info.external_attr = 0o100644 << 16
                archive.writestr(
                    info, data, compress_type=ZIP_DEFLATED, compresslevel=6
                )
        verify(path, entries)
        path.replace(target)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
        verify(
            target,
            static_files() if target.name.endswith("static.zip") else source_files(),
        )
    else:
        package(M / "PawPulse-Edge-static.zip", static_files())
        package(M / "PawPulse-Edge-source.zip", source_files())
        files = [
            WEB / "src" / x for x in ["weights.json", "parity.json", "metrics.json"]
        ]
        files += [
            p
            for p in M.rglob("*")
            if p.is_file() and p.name != "SHA256SUMS" and not p.name.startswith(".")
        ]
        (M / "SHA256SUMS").write_text(
            "".join(
                digest(p.read_bytes()) + "  " + p.relative_to(ROOT).as_posix() + "\n"
                for p in sorted(files)
            )
        )
