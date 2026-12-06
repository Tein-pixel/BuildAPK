#!/usr/bin/env bash
set -Eeuo pipefail

log() { printf '\n[BuildAPK] %s\n' "$*"; }
die() { printf '::error::%s\n' "$*" >&2; exit 1; }

PROJECT_DIR="${PROJECT_DIR:-}"
PROJECT_TYPE="${PROJECT_TYPE:-auto}"
BUILD_MODE="${BUILD_MODE:-debug}"
APP_NAME="${APP_NAME:-BuildAPK App}"
APPLICATION_ID="${APPLICATION_ID:-com.tein.buildapk.generated}"
WEB_URL="${WEB_URL:-}"
WEB_OUTPUT_DIR="${WEB_OUTPUT_DIR:-}"
OUTPUT_DIR="${GITHUB_WORKSPACE:-$PWD}/output"

[[ "$BUILD_MODE" == "auto" || "$BUILD_MODE" == "debug" || "$BUILD_MODE" == "release" ]] || die "BUILD_MODE harus auto, debug, atau release."
[[ -n "$WEB_URL" ]] || [[ "$PROJECT_TYPE" != "web-url" ]] || die "Mode web-url membutuhkan WEB_URL."
[[ -n "$PROJECT_DIR" || "$PROJECT_TYPE" == "web-url" ]] || die "Project directory kosong."
[[ -d "$PROJECT_DIR" || "$PROJECT_TYPE" == "web-url" ]] || die "Project directory tidak ditemukan: $PROJECT_DIR"

# Apply the reviewed, project-scoped compatibility patch before every build attempt.
# The marker makes this idempotent when AI Auto Repair retries the build.
if [[ "$PROJECT_TYPE" == "android" ]] && [[ -f "$PROJECT_DIR/app/build.gradle.kts" ]] && \
   grep -Fq 'applicationId = "com.aistudio.floatingbubbleai.ynzxkv"' "$PROJECT_DIR/app/build.gradle.kts"; then
  FIX_MARKER="$PROJECT_DIR/app/src/main/java/com/example/core/di/AppContainer.kt"
  if [[ -f "$FIX_MARKER" ]] && ! grep -Fq 'configuredFirebaseApp' "$FIX_MARKER"; then
    FIX_PATCH="$GITHUB_WORKSPACE/build-jobs/ai-floating/registration-crash-fix.patch"
    [[ -s "$FIX_PATCH" ]] || die "Patch registrasi lokal tidak ditemukan: $FIX_PATCH"
    command -v patch >/dev/null 2>&1 || die "Perintah patch tidak tersedia di runner."
    log "Menerapkan perbaikan registrasi lokal dan Firebase opsional..."
    patch --batch --forward --fuzz=0 -p1 -d "$PROJECT_DIR" < "$FIX_PATCH"
  fi
fi

mkdir -p "$OUTPUT_DIR"
rm -f "$OUTPUT_DIR"/*.apk
RESULT_BUILD_MODE="$BUILD_MODE"

build_modes() {
  if [[ "$BUILD_MODE" == "auto" ]]; then
    printf '%s\n' debug release
  else
    printf '%s\n' "$BUILD_MODE"
  fi
}

install_js_dependencies() {
  local dir="$1"
  [[ -f "$dir/package.json" ]] || die "package.json tidak ditemukan di $dir"
  cd "$dir"
  if [[ -f pnpm-lock.yaml ]]; then
    corepack enable
    pnpm install --frozen-lockfile
    JS_PM="pnpm"
  elif [[ -f yarn.lock ]]; then
    corepack enable
    local yarn_major
    yarn_major="$(yarn --version | cut -d. -f1)"
    if [[ "$yarn_major" =~ ^[0-9]+$ ]] && (( yarn_major >= 2 )); then
      yarn install --immutable
    else
      yarn install --frozen-lockfile
    fi
    JS_PM="yarn"
  elif [[ -f package-lock.json || -f npm-shrinkwrap.json ]]; then
    npm ci --no-audit --no-fund
    JS_PM="npm"
  else
    npm install --no-audit --no-fund
    JS_PM="npm"
  fi
}

run_web_build_if_available() {
  local dir="$1"
  if node -e "const p=require(process.argv[1]); process.exit(p.scripts && p.scripts.build ? 0 : 1)" "$dir/package.json"; then
    log "Menjalankan build frontend menggunakan $JS_PM..."
    (cd "$dir" && "$JS_PM" run build)
  else
    log "Tidak ada script build; menggunakan file web statis yang sudah tersedia."
  fi
}

run_gradle_task() {
  local gradle_project="$1"
  local task="$2"
  [[ -d "$gradle_project" ]] || die "Folder Android Gradle tidak ditemukan: $gradle_project"
  if [[ -f "$gradle_project/gradlew" && -f "$gradle_project/gradle/wrapper/gradle-wrapper.jar" ]]; then
    (
      cd "$gradle_project"
      chmod +x gradlew
      log "Menjalankan Gradle Wrapper: $task"
      ./gradlew --no-daemon --stacktrace "$task"
    )
  elif command -v gradle >/dev/null 2>&1; then
    (
      cd "$gradle_project"
      if [[ -f gradlew ]]; then
        log "Gradle Wrapper JAR tidak tersedia; memakai Gradle workflow sebagai fallback: $task"
      else
        log "Gradle Wrapper tidak tersedia; memakai Gradle workflow: $task"
      fi
      gradle --no-daemon --stacktrace "$task"
    )
  else
    die "Gradle Wrapper tidak lengkap dan Gradle workflow belum tersedia."
  fi
}

run_gradle_build() {
  local gradle_project="$1"
  local mode task
  while IFS= read -r mode; do
    task="assemble${mode^}"
    log "Mencoba variant Android: $mode"
    if run_gradle_task "$gradle_project" "$task"; then
      RESULT_BUILD_MODE="$mode"
      log "Build berhasil dengan variant: $mode"
      return 0
    fi
    log "Variant $mode gagal; memeriksa fallback berikutnya."
  done < <(build_modes)
  die "Semua variant APK yang diminta gagal dibangun."
}

run_flutter_build() {
  local project_dir="$1"
  local mode
  cd "$project_dir"
  log "Menjalankan flutter pub get..."
  flutter pub get || die "flutter pub get gagal."
  while IFS= read -r mode; do
    log "Mencoba Flutter APK variant: $mode"
    if flutter build apk "--$mode"; then
      RESULT_BUILD_MODE="$mode"
      log "Build Flutter berhasil dengan variant: $mode"
      return 0
    fi
    log "Flutter $mode gagal; memeriksa fallback berikutnya."
  done < <(build_modes)
  die "Semua variant Flutter APK yang diminta gagal dibangun."
}

run_cordova_build() {
  local project_dir="$1"
  local mode
  cd "$project_dir"
  while IFS= read -r mode; do
    log "Mencoba Cordova Android variant: $mode"
    if npx --yes cordova build android "--$mode"; then
      RESULT_BUILD_MODE="$mode"
      return 0
    fi
    log "Cordova $mode gagal; memeriksa fallback berikutnya."
  done < <(build_modes)
  die "Semua variant Cordova Android yang diminta gagal dibangun."
}

collect_apks() {
  local search_root="$1"
  local count=0
  while IFS= read -r -d '' apk; do
    local base
    base="$(basename "$apk")"
    local target="$OUTPUT_DIR/${APP_FILE_NAME}-${RESULT_BUILD_MODE}-${count}-${base}"
    cp "$apk" "$target"
    log "APK siap: $target"
    count=$((count + 1))
  done < <(find "$search_root" -type f -name '*.apk' \
    \( -path '*/build/outputs/apk/*' -o -path '*/outputs/apk/*' -o -path '*/build/app/outputs/flutter-apk/*' \) -print0 2>/dev/null)
  (( count > 0 )) || die "Build selesai tetapi file APK tidak ditemukan."
}

APP_FILE_NAME="$(printf '%s' "$APP_NAME" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-|-$//g')"
[[ -n "$APP_FILE_NAME" ]] || APP_FILE_NAME="app"

case "$PROJECT_TYPE" in
  flutter)
    log "Membangun project Flutter..."
    run_flutter_build "$PROJECT_DIR"
    collect_apks "$PROJECT_DIR"
    ;;

  web-url|web)
    if [[ "$PROJECT_TYPE" == "web-url" ]]; then
      [[ "$WEB_URL" == https://* ]] || die "WEB_URL wajib menggunakan HTTPS."
      WEB_SOURCE=""
      log "Membungkus website HTTPS: $WEB_URL"
    else
      [[ -n "$PROJECT_DIR" ]] || die "Folder source web belum ditentukan."
      if [[ -f "$PROJECT_DIR/package.json" ]]; then
        install_js_dependencies "$PROJECT_DIR"
        run_web_build_if_available "$PROJECT_DIR"
      fi

      if [[ -n "$WEB_OUTPUT_DIR" ]]; then
        WEB_SOURCE="$(realpath -m "$PROJECT_DIR/$WEB_OUTPUT_DIR")"
      else
        WEB_SOURCE=""
        for candidate in dist build www out public; do
          if [[ -f "$PROJECT_DIR/$candidate/index.html" ]]; then
            WEB_SOURCE="$PROJECT_DIR/$candidate"
            break
          fi
        done
        [[ -n "$WEB_SOURCE" ]] || WEB_SOURCE="$PROJECT_DIR"
      fi
      [[ -f "$WEB_SOURCE/index.html" ]] || die "index.html tidak ditemukan. Isi WEB_OUTPUT_DIR jika hasil build berada di folder lain."
      log "Mengemas aset web dari: $WEB_SOURCE"
    fi

    GEN="$RUNNER_TEMP/buildapk-webview"
    rm -rf "$GEN"
    mkdir -p "$GEN"
    cp -a "$GITHUB_WORKSPACE/templates/webview/." "$GEN/"

    python3 - "$GEN" "$APP_NAME" "$APPLICATION_ID" "$WEB_URL" "$([[ "$PROJECT_TYPE" == "web-url" ]] && echo true || echo false)" <<'PY'
import html
import json
import re
import sys
from pathlib import Path

gen = Path(sys.argv[1])
app_name = sys.argv[2]
application_id = sys.argv[3]
web_url = sys.argv[4]
remote = sys.argv[5] == "true"

if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+", application_id):
    raise SystemExit("APPLICATION_ID tidak valid. Gunakan format seperti com.example.app.")
if not app_name.strip() or len(app_name) > 48 or any(ord(c) < 32 for c in app_name):
    raise SystemExit("APP_NAME harus berisi 1-48 karakter yang dapat dicetak.")

package_path = Path(*application_id.split("."))
java_template = gen / "MainActivity.java.template"
java_target = gen / "app" / "src" / "main" / "java" / package_path / "MainActivity.java"
java_target.parent.mkdir(parents=True, exist_ok=True)
java_text = java_template.read_text(encoding="utf-8").replace("__PACKAGE__", application_id)
java_template.unlink()
java_target.write_text(java_text, encoding="utf-8")

start_url_literal = json.dumps(web_url, ensure_ascii=True)
replacements = {
    "__PACKAGE__": application_id,
    "__APP_NAME__": html.escape(app_name, quote=True),
    "__START_URL__": start_url_literal,
    "__LOAD_REMOTE__": "true" if remote else "false",
}
for file in gen.rglob("*"):
    if file.is_file() and file.suffix in {".gradle", ".xml", ".properties"}:
        text = file.read_text(encoding="utf-8")
        for token, value in replacements.items():
            text = text.replace(token, value)
        file.write_text(text, encoding="utf-8")
PY

    if [[ "$PROJECT_TYPE" == "web" ]]; then
      mkdir -p "$GEN/app/src/main/assets/site"
      cp -a "$WEB_SOURCE/." "$GEN/app/src/main/assets/site/"
    fi
    run_gradle_build "$GEN"
    collect_apks "$GEN"
    ;;

  capacitor)
    log "Membangun aplikasi Capacitor..."
    install_js_dependencies "$PROJECT_DIR"
    run_web_build_if_available "$PROJECT_DIR"
    [[ -d "$PROJECT_DIR/android" ]] || die "Folder android/ tidak ada. Jalankan npx cap add android satu kali dan commit hasilnya."
    (cd "$PROJECT_DIR" && npx cap sync android)
    run_gradle_build "$PROJECT_DIR/android"
    collect_apks "$PROJECT_DIR/android"
    ;;

  react-native)
    log "Membangun aplikasi React Native..."
    install_js_dependencies "$PROJECT_DIR"
    [[ -d "$PROJECT_DIR/android" ]] || die "Folder android/ tidak ditemukan. Expo managed project tanpa folder android memerlukan konfigurasi EAS tersendiri."
    run_gradle_build "$PROJECT_DIR/android"
    collect_apks "$PROJECT_DIR/android"
    ;;

  cordova)
    log "Membangun aplikasi Apache Cordova..."
    install_js_dependencies "$PROJECT_DIR"
    run_cordova_build "$PROJECT_DIR"
    collect_apks "$PROJECT_DIR"
    ;;

  android)
    log "Membangun project Android native..."
    ANDROID_ROOT="$PROJECT_DIR"
    if [[ ! -f "$ANDROID_ROOT/settings.gradle" && ! -f "$ANDROID_ROOT/settings.gradle.kts" && -d "$ANDROID_ROOT/android" ]]; then
      ANDROID_ROOT="$ANDROID_ROOT/android"
    fi
    run_gradle_build "$ANDROID_ROOT"
    collect_apks "$ANDROID_ROOT"
    ;;

  *)
    die "PROJECT_TYPE tidak didukung: $PROJECT_TYPE"
    ;;
esac

APK_COUNT="$(find "$OUTPUT_DIR" -maxdepth 1 -type f -name '*.apk' | wc -l | tr -d ' ')"
[[ "$APK_COUNT" -gt 0 ]] || die "Tidak ada APK yang berhasil dibuat."
{
  echo "## BuildAPK berhasil"
  echo
  echo "- Tipe proyek: $PROJECT_TYPE"
  echo "- Mode requested: $BUILD_MODE"
  echo "- Mode built: $RESULT_BUILD_MODE"
  echo "- Nama aplikasi: $APP_NAME"
  echo "- Jumlah APK: $APK_COUNT"
  echo
  echo "Unduh file APK melalui bagian Artifacts pada run GitHub Actions ini."
} >> "${GITHUB_STEP_SUMMARY:-/dev/null}"
log "Selesai. $APK_COUNT file APK tersedia di $OUTPUT_DIR."
