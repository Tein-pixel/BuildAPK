# BuildAPK — Universal APK Builder

Build Android APKs from supported source projects using GitHub Actions. Designed to run from a phone: upload or commit a ZIP/source project, run the workflow, then download the APK from **Actions → workflow run → Artifacts**.

## Supported inputs

- **HTML/CSS/JavaScript** → generated native Android WebView wrapper
- **Website URL** → single-page WebView wrapper (remote page and remote assets need internet)
- **ZIP archive** containing a supported project
- **Android Gradle projects** (Java/Kotlin; Gradle Groovy or Kotlin DSL)
- **Flutter** projects
- **Capacitor** projects
- **Cordova** projects
- **React Native** projects with an Android Gradle project

The workflow can auto-detect common project layouts. Some projects need extra environment variables, private credentials, signing keys, or native dependencies; these are not guessed or fabricated.

## Quick start

1. Open **Actions → Universal APK Builder → Run workflow**.
2. Choose **auto** or a specific project type.
3. Provide **Source URL** (direct ZIP URL or website URL) or **Source path** (a ZIP already committed in this repository, such as `uploads/project.zip`). Provide one source.
4. Optionally set the app name and package ID for HTML/website wrappers.
5. Run the workflow.
6. Open the completed run and download **BuildAPK-output** under Artifacts.

> GitHub's manual workflow form does not provide a native arbitrary-file upload field. For ZIP uploads, either commit the ZIP into this repository and enter its path, or provide a direct downloadable ZIP URL. Do not put private tokens or signing passwords in source URLs.

## Build types and notes

| Type | Input | Notes |
|---|---|---|
| Auto | ZIP or source directory | Detects common project markers |
| HTML | ZIP/folder with `index.html` | Creates a WebView Android project |
| Website URL | Public page URL | Packages a local HTML entry page; remote assets require connectivity |
| Android | Gradle project | Uses the project's wrapper when present |
| Flutter | Flutter project | Builds a debug APK |
| Capacitor | Capacitor project | Requires its Android platform/project to be present or syncable |
| Cordova | Cordova project | Adds Android platform and builds |
| React Native | React Native project | Builds its existing `android/` Gradle project |

## Important limitations

"ZIP to APK" means **build a ZIP that contains an app project**. An arbitrary ZIP of images, documents, or unrelated files cannot become an installable Android app without app code and a defined app experience. This workflow does not decompile or re-sign third-party APKs, bypass app protections, or invent missing project source.

The default output is a **debug APK** for testing. It is not a Play Store release. Release signing should be configured separately with private GitHub Actions secrets.

## Troubleshooting

- Check the workflow run's **Build project** logs.
- Confirm the ZIP contains the project root (or a single top-level project folder).
- For Android projects, include a valid Gradle build and Android module.
- For Flutter, include `pubspec.yaml` and valid platform configuration.
- For Capacitor, include `package.json`, Capacitor configuration, and a usable Android platform.
- For native projects requiring API keys or signing credentials, add them as GitHub Actions secrets and update the workflow deliberately.

## Repository layout

```
.github/workflows/build-apk.yml
scripts/build.sh
README.md
```
