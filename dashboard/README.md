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
4. Paste the token and press **Detect & save**. After repository access is verified, the token is saved in this browser's `localStorage` and reused on later visits. Disconnect removes the saved token. Use this only on a device you control; scripts served from the same website origin can access browser storage.
5. Upload a ZIP or enter an HTTPS URL, select Auto / Debug / Release, and start the build.
6. Watch Build progress for status, Run ID, elapsed time, current workflow steps, and the activity log. Polling checks every 5 seconds while a build is queued or active; Stop polling pauses only the dashboard refresh, not the GitHub Actions job.
7. Download the APK artifact ZIP from Build history when the run succeeds.

Uploads are written under `dashboard-inputs/` so they do not match the repository's automatic `incoming/**/*.zip` push trigger. The dashboard then dispatches the existing `build-apk.yml` workflow explicitly, preventing duplicate builds.

**Important:** the `Tein-pixel/BuildAPK` repository is currently public. ZIP uploads committed to `dashboard-inputs/` are therefore public repository content. Do not upload private projects, passwords, API keys, signing credentials, or personal data until the repository storage is changed to a private upload mechanism.

## Security
The dashboard is a static PWA and talks directly to GitHub REST API. No GitHub token is embedded in the deployed files or repository. Use a dedicated least-privilege fine-grained token, disconnect when finished, and revoke the token when no longer needed. Do not upload secrets or signing credentials in project ZIPs.

## Limitations
- ZIP upload is capped at 20 MB in the browser UI.
- GitHub retains APK artifacts for 14 days and diagnostic artifacts for 7 days, as configured in the workflow.
- Build target is Android APK only. Auto tries Debug, then Release; there is no Linux/Windows desktop or AAB output path.
- AI Auto Repair uses the repository's existing Gemini/Groq/OpenRouter Actions secrets. It runs only for local source ZIP builds after a source build failure; Website URL mode has no local source to patch.
- Static PWA does not provide a server-side account system or shared login sessions.
