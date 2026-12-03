terraform {
  required_version = ">= 1.5.0"
}
locals {
  project_name = "BuildAPK"
  artifact_name = "buildapk-debug.apk"
}
output "showcase_artifact" { value = local.artifact_name }
