object BuildApkShowcase {
    fun artifactName(app: String, build: Int): String =
        "${app.lowercase().replace(Regex("[^a-z0-9]+"), "-")}-$build.apk"
}
fun main() {
    println("BuildAPK · " + BuildApkShowcase.artifactName("Tein Demo", 1))
}
