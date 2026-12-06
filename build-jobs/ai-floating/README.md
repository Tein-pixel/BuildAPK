# AI Floating isolated build

The application source archive is stored as ordered Base64 parts under `incoming/ai-floating-parts/`.
The existing BuildAPK preparation helper reconstructs and validates the ZIP in the temporary runner workspace.
The tiny `incoming/ai-floating-trigger.zip` is only the push-trigger marker; it is not the source project.

The existing `Build APK from Project or ZIP` workflow builds this project. No workflow YAML was modified.
The previous Zero Floating source archive is preserved under `archive/zero-floating-fixed.zip`.
