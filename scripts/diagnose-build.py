#!/usr/bin/env python3
"""Best-effort diagnosis for a failed BuildAPK build log."""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

OUTPUT_DIR = Path(os.environ.get("GITHUB_WORKSPACE", ".")) / "output"
BUILD_OUTCOME = os.environ.get("BUILD_OUTCOME", "").lower()

RULES = [
    ("Java / JDK incompatibility", [
        r"Unsupported class file major version",
        r"UnsupportedClassVersionError",
        r"requires Java [0-9]+",
        r"has been compiled by a more recent version of the Java Runtime",
    ], "Periksa versi JDK yang dipilih terhadap Android Gradle Plugin dan Gradle project."),
    ("Gradle / Android Gradle Plugin incompatibility", [
        r"Minimum supported Gradle version",
        r"is not compatible with the Android Gradle Plugin",
        r"Android Gradle plugin requires Java",
        r"Minimum supported Android Gradle plugin",
        r"Could not determine java version",
    ], "Periksa Gradle Wrapper dan versi Android Gradle Plugin. Toolchain detector sudah memilih versi berdasarkan konfigurasi yang ditemukan; proyek lama mungkin memerlukan penyesuaian khusus."),
    ("Missing Android SDK platform / Build Tools", [
        r"Failed to find target with hash string",
        r"failed to find Build Tools revision",
        r"Android SDK not found",
        r"SDK location not found",
        r"platforms;android-[0-9]+",
    ], "Pastikan compileSdk proyek tersedia dan local.properties menunjuk ke Android SDK runner."),
    ("Missing NDK / CMake", [
        r"NDK not configured",
        r"NDK not found",
        r"Could not find NDK",
        r"Failed to find CMake",
        r"CMAKE_MAKE_PROGRAM",
    ], "Project menggunakan native C/C++. Periksa ndkVersion, CMakeLists.txt, serta komponen NDK/CMake."),
    ("Dependency / network resolution", [
        r"Could not resolve",
        r"Could not GET",
        r"Could not find .*:[^ ]+:[^ ]+",
        r"Read timed out",
        r"Connection timed out",
        r"Network is unreachable",
    ], "Periksa koneksi runner dan repository dependensi seperti Google Maven, Maven Central, npm, atau pub.dev."),
    ("Kotlin compilation", [
        r"e: .*\.kt[:(][0-9]+",
        r"Kotlin compilation failed",
        r"Redeclaration:",
        r"Unresolved reference:",
        r"Duplicate class",
    ], "Periksa pesan compiler Kotlin dan lokasi file/baris yang disebutkan pada log."),
    ("Java compilation", [
        r"error: cannot find symbol",
        r"error: .*\.java:[0-9]+",
        r"Compilation failed",
        r"';' expected",
    ], "Periksa pesan javac, import, nama class, dan kompatibilitas source/target Java."),
    ("Android resources / Manifest", [
        r"AAPT:",
        r"Android resource linking failed",
        r"Manifest merger failed",
        r"resource .* not found",
        r"AndroidManifest\.xml.*error",
    ], "Periksa XML manifest, resource drawable/layout/string, serta atribut yang konflik."),
    ("Gradle wrapper missing / invalid", [
        r"GradleWrapperMain",
        r"gradle-wrapper\.jar.*not found",
        r"Could not find or load main class",
        r"Permission denied.*gradlew",
    ], "Periksa gradlew, gradle-wrapper.jar, dan gradle-wrapper.properties. Pastikan wrapper sesuai AGP."),
    ("Out of memory", [
        r"OutOfMemoryError",
        r"GC overhead limit exceeded",
        r"Gradle build daemon has been stopped",
        r"Java heap space",
    ], "Build kehabisan memori. Kurangi parallel build atau sesuaikan org.gradle.jvmargs di project."),
    ("Web source / frontend output", [
        r"index\.html tidak ditemukan",
        r"package\.json tidak ditemukan",
        r"npm ERR!",
        r"pnpm.*ERR",
        r"yarn.*error",
    ], "Periksa struktur ZIP, script build frontend, dan WEB_OUTPUT_DIR (misalnya dist atau build)."),
]

def main() -> int:
    if BUILD_OUTCOME == "success":
        print("Build berhasil; diagnosis kegagalan tidak diperlukan.")
        return 0

    logs = sorted(OUTPUT_DIR.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not logs:
        message = "Tidak ada file log yang tersedia untuk dianalisis."
        print(message)
        write_summary("## BuildAPK — Failure diagnosis\n\n" + message + "\n")
        return 0

    combined = ""
    for path in logs[:6]:
        try:
            combined += "\n" + path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

    ranked = []
    for label, patterns, hint in RULES:
        hits = []
        for pattern in patterns:
            for match in re.finditer(pattern, combined, re.IGNORECASE | re.MULTILINE):
                line_start = combined.rfind("\n", 0, match.start()) + 1
                line_end = combined.find("\n", match.end())
                if line_end < 0:
                    line_end = len(combined)
                snippet = combined[line_start:line_end].strip()
                if snippet and snippet not in hits:
                    hits.append(snippet[:360])
                if len(hits) >= 3:
                    break
            if len(hits) >= 3:
                break
        if hits:
            ranked.append((len(hits), label, hint, hits))

    ranked.sort(key=lambda row: row[0], reverse=True)
    lines = ["## BuildAPK — Failure diagnosis", ""]
    lines.append("Diagnosis ini berbasis pola log dan bersifat indikatif, bukan kepastian penyebab.")
    lines.append("")
    if ranked:
        lines.append("### Kemungkinan penyebab")
        for _, label, hint, hits in ranked[:4]:
            lines.append("- **" + label + "**")
            lines.append("  - " + hint)
            for snippet in hits[:2]:
                lines.append("  - Log: `" + snippet.replace("`", "'") + "`")
    else:
        lines.append("Tidak ada pola error umum yang cocok. Periksa diagnostic log lengkap.")
    lines.append("")
    lines.append("### Log yang diperiksa")
    for path in logs[:6]:
        lines.append("- `" + path.name + "`")
    report = "\n".join(lines) + "\n"
    print(report)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "build-diagnosis.md").write_text(report, encoding="utf-8")
    write_summary(report)
    return 0

def write_summary(report: str) -> None:
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write(report + "\n")

if __name__ == "__main__":
    sys.exit(main())
