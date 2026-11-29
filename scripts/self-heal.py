#!/usr/bin/env python3
"""Apply conservative Android build-workspace repairs.

Only the extracted temporary workspace is changed. The uploaded ZIP and the
repository source are not rewritten by this script.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

project_text = os.environ.get("PROJECT_DIR", "").strip()
project_type = os.environ.get("PROJECT_TYPE", "auto").strip().lower()
android_sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT", "")
wrapper_path_text = os.environ.get("WRAPPER_PATH", "").strip()
wrapper_target = os.environ.get("WRAPPER_TARGET_VERSION", "").strip()

report: list[dict[str, str]] = []

def record(name: str, path: Path, detail: str) -> None:
    report.append({"repair": name, "path": str(path), "detail": detail})
    print("[Self-heal] " + name + ": " + detail, flush=True)

def update_local_properties(root: Path) -> None:
    if not android_sdk:
        return
    path = root / "local.properties"
    try:
        old = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
    except OSError:
        old = ""
    lines = [line for line in old.splitlines() if not line.strip().startswith("sdk.dir=")]
    lines.append("sdk.dir=" + android_sdk)
    updated = "\n".join(lines).rstrip() + "\n"
    if updated != old:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(updated, encoding="utf-8")
        record("local.properties", path, "Set sdk.dir to the runner Android SDK.")

def fix_wrapper(root: Path) -> None:
    candidates = [root / "gradle" / "wrapper" / "gradle-wrapper.properties"]
    if project_type in {"flutter", "capacitor", "react-native"}:
        candidates.append(root / "android" / "gradle" / "wrapper" / "gradle-wrapper.properties")
    if project_type == "cordova":
        candidates.append(root / "platforms" / "android" / "gradle" / "wrapper" / "gradle-wrapper.properties")

    for path in candidates:
        if not path.is_file():
            continue
        try:
            old = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        updated = re.sub(
            r"(?m)^(distributionUrl=)http(\\?)://",
            lambda match: match.group(1) + "https" + match.group(2) + "://",
            old,
        )
        if wrapper_target and wrapper_path_text and str(path.resolve()) == str(Path(wrapper_path_text).resolve()):
            updated = re.sub(
                r"(?m)^(distributionUrl=.*?/gradle-)\\d+(?:\\.\\d+){1,3}(-(?:bin|all)\\.zip)$",
                lambda match: match.group(1) + wrapper_target + match.group(2),
                updated,
                count=1,
            )
        if updated != old:
            path.write_text(updated, encoding="utf-8")
            record("Gradle wrapper compatibility", path, "Updated distribution URL to HTTPS and applied the detected minimum Gradle version when required.")

def make_gradlew_executable(root: Path) -> None:
    candidates = [root / "gradlew"]
    if project_type in {"flutter", "capacitor", "react-native"}:
        candidates.append(root / "android" / "gradlew")
    if project_type == "cordova":
        candidates.append(root / "platforms" / "android" / "gradlew")
    for path in candidates:
        if path.is_file():
            try:
                path.chmod(path.stat().st_mode | 0o111)
                record("Gradle wrapper permissions", path, "Ensured gradlew is executable.")
            except OSError as exc:
                print("[Self-heal] Could not chmod " + str(path) + ": " + str(exc), flush=True)

def main() -> None:
    if not project_text:
        print("[Self-heal] Skipped: this build mode has no local project source (for example, Website URL).", flush=True)
        return
    root = Path(project_text).resolve()
    if not root.is_dir():
        print("[Self-heal] Skipped: project directory is missing.", flush=True)
        return

    roots = [root]
    if project_type in {"flutter", "capacitor", "react-native"} and (root / "android").is_dir():
        roots.append(root / "android")
    if project_type == "cordova" and (root / "platforms" / "android").is_dir():
        roots.append(root / "platforms" / "android")

    for candidate in roots:
        update_local_properties(candidate)
        fix_wrapper(candidate)
        make_gradlew_executable(candidate)

    output = os.environ.get("GITHUB_STEP_SUMMARY")
    if output:
        with open(output, "a", encoding="utf-8") as stream:
            stream.write("## BuildAPK self-heal report\n\n")
            if report:
                for item in report:
                    stream.write("- **" + item["repair"] + "** — " + item["detail"] + " (" + item["path"] + ")\n")
            else:
                stream.write("No compatibility adjustments were required.\n")
            stream.write("\n")

    json_path = os.environ.get("SELF_HEAL_REPORT", "")
    if json_path:
        Path(json_path).write_text(json.dumps(report, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
