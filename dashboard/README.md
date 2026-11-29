# BuildAPK Studio Dashboard

Mobile-first PWA for the existing `Tein-pixel/BuildAPK` GitHub Actions builder.

## Deploy on Vercel
- Import this repository into Vercel.
- Set Root Directory to `dashboard`.
- Framework preset: Other.
- Build command: leave empty.
- Output directory: leave empty (static files at root).
- Deploy.

## Use
1. Open the deployed HTTPS URL on Android.
2. Create a fine-grained GitHub token limited to `Tein-pixel/BuildAPK`.
3. Grant Contents: Read and write; Actions: Read and write.
4. Paste token into the dashboard. It is kept in page memory only and not stored in localStorage/cookies.
5. Upload a ZIP or enter an HTTPS URL, configure options, and start build.
6. Refresh Recent Builds and download the artifact ZIP when complete.

Uploads are written under `dashboard-inputs/` so they do not match the repository's automatic `incoming/**/*.zip` push trigger. The dashboard then dispatches the existing `build-apk.yml` workflow explicitly, preventing duplicate builds.

## Security
The dashboard is a static PWA and talks directly to GitHub REST API. No GitHub token is embedded in the deployed files or repository. Use a dedicated least-privilege fine-grained token, disconnect when finished, and revoke the token when no longer needed. Do not upload secrets or signing credentials in project ZIPs.

## Limitations
- ZIP upload is capped at 20 MB in the browser UI.
- GitHub retains APK artifacts for 14 days and diagnostics for 7 days, as configured in the existing workflow.
- AI Auto Repair uses the repository's existing Gemini/Groq/OpenRouter Actions secrets.
- Static PWA does not provide a server-side account system or shared login sessions.
