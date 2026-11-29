# BuildAPK — Universal APK Builder

Build Android APKs from supported source projects with GitHub Actions. You can use it entirely from a phone: add a project ZIP to this repository, let the upload trigger a build, or run the workflow manually.

**Repository visibility:** this repository is currently public. ZIP files committed under `incoming/` or `dashboard-inputs/` are public repository contents. Do not upload private source code, API keys, signing credentials, passwords, or personal data through the dashboard until uploads use private storage.

## Supported builders

| Input / project | Output | How it works |
|---|---|---|
| HTML, CSS, JavaScript | APK | Generates an Android WebView wrapper and packages local web assets |
| Website URL | APK | Creates a WebView app that opens an HTTPS website |
| ZIP to APK | APK | Safely extracts a ZIP, detects its project type, then builds it |
| Android Java / Kotlin | APK | Builds an existing Android Gradle project |
| Flutter | APK | Runs Flutter dependency resolution and APK build |
| React Native | APK | Builds the existing `android/` Gradle project |
| Capacitor | APK | Installs JS dependencies, syncs Capacitor, then builds Android |
| Apache Cordova | APK | Installs JS dependencies and builds the Android platform |

**Auto detection** checks common project markers. You can also select a project type manually if detection is ambiguous.

## Toolchain detection and automatic recovery

Before the build, BuildAPK inspects the Android project for its Android Gradle Plugin (AGP), Gradle wrapper, compile SDK, and native C/C++ requirements. It selects a JDK and Gradle version from the detected versions and a compatibility mapping, then installs a missing compile SDK or NDK/CMake components when those are identified.

The temporary extracted project workspace also receives conservative setup repairs when needed: Android SDK path setup, Gradle wrapper HTTPS/minimum-version adjustment, and executable permission for `gradlew`. These changes are applied to the temporary GitHub Actions workspace, not committed back into the uploaded ZIP.

The **Auto** APK variant tries `assembleDebug` first and then `assembleRelease` if Debug fails. Flutter and Cordova use their corresponding APK build commands. BuildAPK does not currently offer Linux/Windows desktop output or an AAB-only build option.

When the build fails, a best-effort diagnostic step scans recent build logs for common Java/JDK, Gradle/AGP, Android SDK/NDK, dependency, Kotlin/Java compilation, resource/manifest, wrapper, memory, and web-output errors. The report is uploaded with the diagnostic artifact. It ranks likely causes; it is not a guarantee that the diagnosis is correct or that every problem can be auto-fixed.


## Fastest way from a phone: ZIP upload

1. Open this repository in GitHub.
2. Open the `incoming/` folder.
3. Upload your project ZIP there (for example, `incoming/my-app.zip`).
4. Commit the upload. The `Build APK from Project or ZIP` workflow starts automatically.
5. Open **Actions**, select the latest run, and wait for it to finish.
6. Download the APK from the run's **Artifacts** section.

The automatic upload trigger is configured for ZIP files inside `incoming/`.

## Manual build

1. Open **Actions → Build APK from Project or ZIP → Run workflow**.
2. Set `project_path` to a ZIP path such as `incoming/my-app.zip`, or to a project folder.
3. Choose `project_type = auto` or select the matching type.
4. For a website, choose `web-url` and enter an HTTPS address in `web_url`.
5. For HTML/Web projects, optionally set `app_name` and `application_id`.
6. Choose `auto` (default) to try Debug first and Release if Debug fails; or force `debug` / `release`. Release builds still need valid signing configuration.
7. Leave `ai_auto_repair = enabled` to allow AI repair after a failed build, or choose `disabled` to skip it.
8. Start the workflow and download the APK artifact when it succeeds.

## AI Auto Repair

AI repair runs only after `scripts/build-apk.sh` fails for a project with a local source folder. It is not used in `web-url` mode and cannot repair failures that happen earlier in the workflow, such as project detection or Android SDK / Gradle setup. When eligible, BuildAPK sends a redacted build-log excerpt and a limited source snapshot to the configured providers in this order:

1. Google Gemini (`GEMINI_API_KEY`, default model `gemini-3.5-flash`)
2. Groq (`GROQ_API_KEY`, default model `openai/gpt-oss-120b`)
3. OpenRouter (`OPENROUTER_API_KEY`, default model `openrouter/auto`)

Add the keys under **Settings → Secrets and variables → Actions → Repository secrets**. All three are optional; at least one is needed for AI repair. Model IDs can be overridden with the repository variables `GEMINI_MODEL`, `GROQ_MODEL`, and `OPENROUTER_MODEL` if you prefer another model available to your account.

The repair loop is limited to three rounds after the original build. AI can only propose small text-file patches inside the extracted project and cannot edit the BuildAPK workflow or its repair/build scripts. Credential files, signing material, local Gradle properties, lockfiles, and files that appear to contain secrets are excluded from the source snapshot and patch allowlist. AI keys are removed from the environment before the actual build process starts.

**Privacy and persistence:** a repair request sends the selected source snippets and a redacted build-log excerpt to the provider that handles the request. Do not upload projects containing secrets or private customer data. Patches exist only in the temporary GitHub Actions runner for that build; they are not automatically committed back to the repository. Successful APKs and diagnostic logs are uploaded as separate artifacts.

AI repair is best-effort. It cannot guarantee that every project or build error can be fixed automatically.

## Input details and limitations

- A ZIP must contain an actual application project. A ZIP containing only photos, PDFs, or unrelated files cannot become an APK without app code and an app experience.
- HTML projects need an `index.html` file. JavaScript projects with `package.json` may run their `build` script; set `web_output_dir` if the built `index.html` is not in a standard output folder.
- Website URL mode requires HTTPS. The resulting app loads the remote website; it does not download and offline-package the entire site.
- Android projects need valid Gradle files and an Android application module.
- Flutter projects need `pubspec.yaml` and a valid Android platform configuration.
- React Native projects need an `android/` Gradle project. Expo managed projects without one need a separate EAS workflow.
- Capacitor projects need their Android platform folder checked in. If it is missing, add the Android platform locally and commit it first.
- Cordova projects need a valid `config.xml` and Android platform compatibility.
- Some projects need private API keys, native SDKs, NDK versions, signing credentials, or environment variables. These must be configured explicitly; the workflow cannot safely invent them.
- The default build is for testing. A Play Store-ready release needs a properly configured signing key and release configuration.

## Safety

ZIP extraction rejects path traversal, symbolic links, oversized archives, and excessive file counts. Only upload source code you trust. Never commit signing passwords, API secrets, or private tokens into the repository.

## Build output

Successful runs upload APK files as an artifact named `BuildAPK-{run number}-{attempt}`. Artifacts are retained for 14 days. Build logs and the failure-diagnosis report are uploaded in a separate diagnostic artifact and retained for 7 days.

## Repository structure

```
.github/workflows/build-apk.yml
scripts/prepare-project.py
scripts/detect-toolchain.py
scripts/self-heal.py
scripts/build-apk.sh
scripts/auto-repair.py
scripts/diagnose-build.py
templates/webview/
incoming/
output/                  # generated in CI; not committed
```
