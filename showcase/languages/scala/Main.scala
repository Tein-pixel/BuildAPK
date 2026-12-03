object Main {
  def artifactName(app: String, build: Int): String =
    s"${app.toLowerCase.replaceAll("[^a-z0-9]+", "-")}-$build.apk"
  def main(args: Array[String]): Unit =
    println("BuildAPK · " + artifactName("Tein Demo", 1))
}
