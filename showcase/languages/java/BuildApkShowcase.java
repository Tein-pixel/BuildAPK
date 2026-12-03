public final class BuildApkShowcase {
    private BuildApkShowcase() {}
    public static String artifactName(String app, int build) {
        return app.toLowerCase().replaceAll("[^a-z0-9]+", "-") + "-" + build + ".apk";
    }
    public static void main(String[] args) {
        System.out.println("BuildAPK · " + artifactName("Tein Demo", 1));
    }
}
