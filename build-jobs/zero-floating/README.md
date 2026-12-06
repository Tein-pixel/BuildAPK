# Zero Floating — isolated build lane

This folder is the independent build lane for the source archive at
`incoming/zero-floating-fixed.zip`.

- The original BuildAPK workflows and YAML files are left unchanged.
- The dedicated workflow is `.github/workflows/isolated-zero-floating.yml`.
- The workflow extracts the ZIP into the temporary runner workspace and builds a Debug APK.
- Build outputs are uploaded as GitHub Actions artifacts; source files in the ZIP are not rewritten.

Build attempt 2: rerun after correcting the Android SDK package-list formatting.
