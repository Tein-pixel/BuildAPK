#!/usr/bin/env python3
"""Detect Android toolchain requirements before GitHub Actions installs it.

This is a lightweight BuildAPK adaptation of AndroidForge's toolchain detector.
It reads project files only; it does not modify the uploaded source.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

PROJECT_DIR = Path(os.environ.get("PROJECT_DIR", "")).resolve() if os.environ.get("PROJECT_DIR") else None
PROJECT_TYPE = os.environ.get("PROJECT_TYPE", "auto").strip().lower()
DEFAULT_GRADLE = "8.9"
DEFAULT_NDK = "26.1.10909125"

AGP_TO_GRADLE = {
    "9.5": "9.6.0", "9.4": "9.6.0", "9.3": "9.5.0",
    "9.2": "9.4.1", "9.1": "9.3.1", "9.0": "9.1.0",
    "8.13": "8.13", "8.12": "8.13", "8.11": "8.13",
    "8.10": "8.11.1", "8.9": "8.11.1", "8.8": "8.10.2",
    "8.7": "8.9", "8.6": "8.7", "8.5": "8.7", "8.4": "8.6",
    "8.3": "8.4", "8.2": "8.2", "8.1": "8.0", "8.0": "8.0",
    "7.4": "7.5", "7.3": "7.4", "7.2": "7.3.3", "7.1": "7.2",
    "7.0": "7.0", "4.2": "6.7.1", "4.1": "6.5", "4.0": "6.1.1",
    "3.6": "5.6.4", "3.5": "5.4.1", "3.4": "5.1.1",
    "3.3": "4.10.1", "3.2": "4.6", "3.1": "4.4", "3.0": "4.1",
    "2.3": "3.3",
}

def version_tuple(value: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", value or "")
    return tuple(int(p) for p in parts[:4]) if parts else (0,)

def pick_agp_gradle(agp: str) -> str | None:
    parts = agp.split(".")
    for count in range(len(parts), 0, -1):
        key = ".".join(parts[:count])
        if key in AGP_TO_GRADLE:
            return AGP_TO_GRADLE[key]
    major = parts[0] if parts else ""
    if major == "8":
        return DEFAULT_GRADLE
    return None

def android_scan_root(root: Path) -> Path:
    if PROJECT_TYPE in {"capacitor", "react-native"} and (root / "android").is_dir():
        return root / "android"
    if PROJECT_TYPE == "cordova" and (root / "platforms" / "android").is_dir():
        return root / "platforms" / "android"
    return root

def read_build_files(root: Path) -> list[tuple[Path, str]]:
    results: list[tuple[Path, str]] = []
    ignored = {".git", "node_modules", ".gradle", "build", ".dart_tool"}
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ignored]
        for name in files:
            if name not in {"build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts", "libs.versions.toml"}:
                continue
            path = Path(current) / name
            try:
                if path.stat().st_size > 256_000:
                    continue
                results.append((path, path.read_text(encoding="utf-8", errors="replace")))
            except OSError:
                continue
        if len(results) >= 150:
            break
    return results

def find_agp(contents: list[str]) -> str:
    patterns = [
        r"com\.android\.tools\.build:gradle[:=\s]+['\"]?(\d+(?:\.\d+){1,3})",
        r"id\s*\(?\s*['\"]com\.android\.(?:application|library|test)\s*['\"]\)?\s*version\s*['\"]?(\d+(?:\.\d+){1,3})",
        r"\bagp\s*=\s*['\"](\d+(?:\.\d+){1,3})['\"]",
    ]
    for content in contents:
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1)
    return ""

def find_wrapper_version(root: Path) -> tuple[str, Path | None]:
    candidates = [
        root / "gradle" / "wrapper" / "gradle-wrapper.properties",
        root / "android" / "gradle" / "wrapper" / "gradle-wrapper.properties",
    ]
    if PROJECT_TYPE in {"capacitor", "react-native"}:
        candidates.insert(0, root / "android" / "gradle" / "wrapper" / "gradle-wrapper.properties")
    if PROJECT_TYPE == "cordova":
        candidates.insert(0, root / "platforms" / "android" / "gradle" / "wrapper" / "gradle-wrapper.properties")
    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        match = re.search(r"gradle-([0-9]+(?:\.[0-9]+){1,3})-(?:bin|all)\.zip", text)
        return (match.group(1) if match else "", path)
    return "", None

def find_compile_sdk(contents: list[str]) -> str:
    values: list[int] = []
    patterns = [
        re.compile(r"\bcompileSdk(?:Version)?\s*(?:=\s*)?(?:\(?\s*)?['\"]?(\d{2,3})", re.IGNORECASE),
        # AGP 9+ supports the typed DSL: compileSdk { version = release(36) { ... } }
        re.compile(r"\bcompileSdk\s*\{[\s\S]{0,1500}?\brelease\s*\(\s*(\d{2,3})\s*\)", re.IGNORECASE),
    ]
    for content in contents:
        for pattern in patterns:
            for match in pattern.finditer(content):
                try:
                    values.append(int(match.group(1)))
                except ValueError:
                    pass
    return str(max(values)) if values else ""

def find_ndk_version(contents: list[str]) -> str:
    for content in contents:
        match = re.search(r"\bndkVersion\s*(?:=\s*)?['\"](\d+(?:\.\d+){1,3})['\"]", content)
        if match:
            return match.group(1)
    return ""

def has_native_code(root: Path, contents: list[str]) -> bool:
    if any(("externalNativeBuild" in c or "ndkBuild" in c) for c in contents):
        return True
    markers = {"CMakeLists.txt", "Android.mk", "Application.mk"}
    extensions = {".c", ".cc", ".cpp", ".cxx"}
    ignored = {".git", "node_modules", ".gradle", "build", ".dart_tool"}
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ignored]
        if markers.intersection(files) or any(Path(name).suffix.lower() in extensions for name in files):
            return True
    return False

def choose_jdk(agp: str, gradle: str) -> str:
    if PROJECT_TYPE == "flutter":
        return "17"
    agp_major = version_tuple(agp)[0] if agp else 0
    gradle_major = version_tuple(gradle)[0] if gradle else 0
    if agp_major >= 8 or gradle_major >= 8:
        return "17"
    if agp_major in (4, 7) or gradle_major == 7:
        return "11"
    if agp_major in (2, 3) or (gradle_major and gradle_major <= 6):
        return "8"
    return "17"

def main() -> None:
    root = PROJECT_DIR
    scan_root = android_scan_root(root) if root and root.is_dir() else None
    if scan_root and not scan_root.is_dir():
        scan_root = root
    files = read_build_files(scan_root) if scan_root else []
    contents = [text for _, text in files]
    agp = find_agp(contents)
    wrapper_version, wrapper_path = find_wrapper_version(root) if root else ("", None)
    min_gradle = pick_agp_gradle(agp) if agp else None

    wrapper_target = ""
    if wrapper_version:
        if min_gradle and version_tuple(wrapper_version) < version_tuple(min_gradle):
            gradle_version = min_gradle
            wrapper_target = min_gradle
        else:
            gradle_version = wrapper_version
    else:
        gradle_version = min_gradle or DEFAULT_GRADLE

    jdk_version = choose_jdk(agp, gradle_version)
    compile_sdk = find_compile_sdk(contents)
    ndk_version = find_ndk_version(contents)
    needs_ndk = has_native_code(scan_root, contents) if scan_root else False
    if ndk_version:
        needs_ndk = True
    if needs_ndk and not ndk_version:
        ndk_version = DEFAULT_NDK

    result = {
        "project_type": PROJECT_TYPE,
        "project_root": str(root) if root else "",
        "android_root": str(scan_root) if scan_root else "",
        "agp_version": agp,
        "gradle_wrapper_version": wrapper_version,
        "gradle_version": gradle_version,
        "wrapper_target_version": wrapper_target,
        "wrapper_path": str(wrapper_path) if wrapper_path else "",
        "jdk_version": jdk_version,
        "compile_sdk": compile_sdk,
        "needs_ndk": needs_ndk,
        "ndk_version": ndk_version,
    }
    print(json.dumps(result, indent=2), flush=True)

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as stream:
            for key, value in result.items():
                stream.write(key + "=" + (str(value).lower() if isinstance(value, bool) else str(value)) + "\n")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("## Detected Android toolchain\n\n")
            stream.write("| Component | Version / status |\n|---|---|\n")
            for label, key in [
                ("AGP", "agp_version"), ("Gradle", "gradle_version"),
                ("JDK", "jdk_version"), ("Compile SDK", "compile_sdk"),
                ("NDK", "ndk_version"),
            ]:
                stream.write("| " + label + " | " + (str(result[key]) or "not detected") + " |\n")
            stream.write("| Native code | " + ("yes" if needs_ndk else "no") + " |\n")

if __name__ == "__main__":
    main()
