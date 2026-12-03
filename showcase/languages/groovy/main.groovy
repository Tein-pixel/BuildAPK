String artifactName(String app, int build) {
    def slug = app.toLowerCase().replaceAll(/[^a-z0-9]+/, '-')
    return "${slug}-${build}.apk"
}
println "BuildAPK · ${artifactName('Tein Demo', 1)}"
