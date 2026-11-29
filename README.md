# BuildAPK — Universal APK Builder

Build Android APKs from supported source projects with GitHub Actions. You can use it entirely from a phone: add a project ZIP to this repository, let the upload trigger a build, or run the workflow manually.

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
6. Choose `debug` for testing. Choose `release` only if the project is configured for release signing.
7. Start the workflow and download the APK artifact when it succeeds.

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

Successful runs upload APK files as an artifact named `BuildAPK-{run number}-{attempt}`. Artifacts are retained for 14 days.

## Repository structure

```
.github/workflows/build-apk.yml
scripts/prepare-project.py
scripts/build-apk.sh
templates/webview/
incoming/
output/                  # generated in CI; not committed
```
