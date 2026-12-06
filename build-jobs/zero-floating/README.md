# Zero Floating isolated build lane

This directory is intentionally separate from the existing BuildAPK workflow configuration.

Source archive: `incoming/zero-floating-fixed.zip`

Dedicated workflow: `.github/workflows/isolated-zero-floating.yml`

The workflow builds a Debug APK in a temporary GitHub Actions workspace and publishes the APK as a downloadable artifact. It does not rewrite the source ZIP or modify the existing workflows.
