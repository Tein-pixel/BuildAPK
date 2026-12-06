#!/usr/bin/env python3
"""Safely unpack an optional ZIP and identify a supported Android project."""
from __future__ import annotations

import base64
import binascii
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path, PurePosixPath

WORKSPACE = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
RUNNER_TEMP = Path(os.environ.get("RUNNER_TEMP", "/tmp")).resolve()
SOURCE_PATH = os.environ.get("SOURCE_PATH", "incoming").strip()
REQUESTED_TYPE = os.environ.get("REQUESTED_PROJECT_TYPE", "auto").strip().lower()
WEB_URL = os.environ.get("WEB_URL", "").strip()
MAX_FILES = 10000
MAX_UNCOMPRESSED = 1_500_000_000
ALLOWED_TYPES = {"auto", "web", "html", "web-url", "android", "flutter", "react-native", "capacitor", "cordova"}


def fail(message: str) -> None:
    print(f"::error::{message}")
    raise SystemExit(1)


def is_inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def extract_zip_safely(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    total_size = 0
    try:
        with zipfile.ZipFile(archive) as zf:
            items = zf.infolist()
            if len(items) > MAX_FILES:
                fail(f"ZIP berisi terlalu banyak file (maksimum {MAX_FILES}).")
            for item in items:
                name = item.filename
                posix = PurePosixPath(name)
                if not name or name.startswith(("/", "\\")) or "\\" in name or any(part in ("..", "") for part in posix.parts):
                    fail(f"Path berbahaya ditemukan di ZIP: {name!r}")
                if posix.parts and ":" in posix.parts[0]:
                    fail(f"Path drive tidak diizinkan di ZIP: {name!r}")
                mode = (item.external_attr >> 16) & 0o170000
                if mode == 0o120000:
                    fail(f"Symbolic link tidak diizinkan di ZIP: {name!r}")
                total_size += item.file_size
                if total_size > MAX_UNCOMPRESSED:
                    fail("Ukuran hasil ekstraksi ZIP melebihi batas 1,5 GB.")
                target = (destination / Path(*posix.parts)).resolve()
                if not is_inside(target, destination.resolve()):
                    fail(f"ZIP mencoba menulis di luar folder ekstraksi: {name!r}")
            for item in items:
                relative = Path(*PurePosixPath(item.filename).parts)
                if item.is_dir():
                    (destination / relative).mkdir(parents=True, exist_ok=True)
                    continue
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(item, "r") as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output, length=1024 * 1024)
    except zipfile.BadZipFile:
        fail("File dengan ekstensi ZIP bukan arsip ZIP yang valid.")
    except (OSError, RuntimeError, zipfile.LargeZipFile) as exc:
        fail(f"Gagal mengekstrak ZIP: {exc}")


def collapse_single_folder(root: Path) -> Path:
    current = root
    while True:
        entries = [p for p in current.iterdir() if p.name not in {".DS_Store", "__MACOSX"}]
        if len(entries) == 1 and entries[0].is_dir():
            current = entries[0]
        else:
            return current


def read_package(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def detect_type(root: Path) -> str:
    if (root / "pubspec.yaml").is_file():
        return "flutter"

    package_file = root / "package.json"
    package = read_package(package_file) if package_file.is_file() else {}
    deps = {}
    deps.update(package.get("dependencies", {}) if isinstance(package.get("dependencies"), dict) else {})
    deps.update(package.get("devDependencies", {}) if isinstance(package.get("devDependencies"), dict) else {})
    has_android = (root / "android").is_dir()

    if has_android and any((root / name).is_file() for name in ("capacitor.config.ts", "capacitor.config.js", "capacitor.config.json")):
        return "capacitor"
    if has_android and ("@capacitor/android" in deps or "@capacitor/core" in deps):
        return "capacitor"
    if (root / "config.xml").is_file() and (package_file.is_file() or (root / "www").is_dir()):
        return "cordova"
    if has_android and ("react-native" in deps or "expo" in deps):
        return "react-native"

    native_markers = (
        root / "settings.gradle",
        root / "settings.gradle.kts",
        root / "gradlew",
        root / "app" / "build.gradle",
        root / "app" / "build.gradle.kts",
    )
    if any(p.is_file() for p in native_markers):
        return "android"

    if (root / "index.html").is_file() or package_file.is_file():
        return "web"
    return "unknown"


def find_project_root(root: Path) -> Path:
    root = collapse_single_folder(root)
    if detect_type(root) != "unknown":
        return root

    candidates = []
    for current, dirs, _files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", ".gradle", "build", "__MACOSX"}]
        current_path = Path(current)
        if detect_type(current_path) != "unknown":
            candidates.append(current_path)
        if len(candidates) > 2:
            break
    if len(candidates) == 1:
        return candidates[0]
    return root


def main() -> None:
    if REQUESTED_TYPE not in ALLOWED_TYPES:
        fail(f"Tipe proyek tidak dikenal: {REQUESTED_TYPE}")

    project_dir: Path | None = None
    if WEB_URL and not WEB_URL.startswith("https://"):
        fail("WEB_URL harus menggunakan HTTPS.")

    if WEB_URL and REQUESTED_TYPE == "web-url":
        project_dir = None
    elif SOURCE_PATH:
        # Support large source archives stored as ordered Base64 parts.
        # The normal incoming ZIP trigger remains a tiny valid ZIP; the
        # reconstructed payload lives only in RUNNER_TEMP and is never committed.
        chunk_dir = WORKSPACE / "incoming" / "ai-floating-parts" if SOURCE_PATH == "incoming" else None
        source = None
        if chunk_dir and chunk_dir.is_dir():
            chunks = sorted(chunk_dir.glob("part-*.b64"))
            if chunks:
                reconstructed = RUNNER_TEMP / "ai-floating-preserved-source.zip"
                reconstructed.parent.mkdir(parents=True, exist_ok=True)
                try:
                    with reconstructed.open("wb") as archive_out:
                        for chunk in chunks:
                            encoded = chunk.read_text(encoding="ascii").strip()
                            if not encoded:
                                fail(f"Bagian ZIP kosong: {chunk.name}")
                            archive_out.write(base64.b64decode(encoded, validate=True))
                    with zipfile.ZipFile(reconstructed) as archive_check:
                        bad_member = archive_check.testzip()
                        if bad_member:
                            fail(f"ZIP hasil rekonstruksi rusak pada file: {bad_member}")
                except (OSError, UnicodeError, binascii.Error, zipfile.BadZipFile) as exc:
                    fail(f"Gagal merekonstruksi ZIP dari bagian Base64: {exc}")
                source = reconstructed

        if source is None:
            source = (WORKSPACE / SOURCE_PATH).resolve()
            if not is_inside(source, WORKSPACE):
                fail("project_path harus berada di dalam repository.")
        if source.is_dir():
            zip_files = sorted(source.rglob("*.zip"))
            zip_files = [p for p in zip_files if p.is_file() and not any(part in {".git", "node_modules"} for part in p.parts)]
            if len(zip_files) == 1 and detect_type(source) == "unknown":
                source = zip_files[0]
            elif len(zip_files) > 1 and detect_type(source) == "unknown":
                fail(f"Ditemukan {len(zip_files)} ZIP di folder. Tentukan project_path ke satu file ZIP secara langsung.")
        if source.is_file() and source.suffix.lower() == ".zip":
            extract_dir = RUNNER_TEMP / "buildapk-source"
            if extract_dir.exists():
                shutil.rmtree(extract_dir)
            extract_zip_safely(source, extract_dir)
            project_dir = find_project_root(extract_dir)
        elif source.is_dir():
            project_dir = find_project_root(source)
        else:
            fail(f"project_path tidak ditemukan: {SOURCE_PATH}")
    elif REQUESTED_TYPE != "web-url":
        fail("Isi project_path atau berikan WEB_URL untuk mode web-url.")

    if REQUESTED_TYPE == "web-url":
        detected = "web-url"
        if not WEB_URL:
            fail("Mode web-url membutuhkan WEB_URL HTTPS.")
    elif REQUESTED_TYPE in {"web", "html"}:
        detected = "web"
    elif REQUESTED_TYPE == "auto":
        detected = detect_type(project_dir) if project_dir else "unknown"
    else:
        detected = REQUESTED_TYPE

    if detected == "unknown":
        fail("Jenis proyek tidak terdeteksi. Pilih project_type secara manual dan pastikan ZIP berisi source project.")
    if detected == "flutter" and project_dir and not (project_dir / "pubspec.yaml").is_file():
        fail("Project Flutter harus memiliki pubspec.yaml pada folder project.")
    if detected == "web" and project_dir and not (project_dir / "index.html").is_file() and not (project_dir / "package.json").is_file():
        fail("Project HTML/Web harus memiliki index.html atau package.json.")
    if detected in {"android", "capacitor", "react-native", "cordova"} and not project_dir:
        fail("Project source tidak ditemukan.")

    if project_dir:
        print(f"Project root: {project_dir}")
    print(f"Detected project type: {detected}")
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as out:
            out.write(f"project_type={detected}\n")
            out.write(f"project_dir={project_dir or ''}\n")


if __name__ == "__main__":
    main()
