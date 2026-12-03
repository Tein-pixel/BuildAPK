artifact_name <- function(app, build) {
  slug <- tolower(gsub("[^a-z0-9]+", "-", app))
  paste0(slug, "-", build, ".apk")
}
cat("BuildAPK ·", artifact_name("Tein Demo", 1), "\n")
