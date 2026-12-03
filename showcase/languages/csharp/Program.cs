using System;
public static class Program {
    public static string ArtifactName(string app, int build) =>
        app.Trim().ToLowerInvariant().Replace(' ', '-') + "-" + build + ".apk";
    public static void Main() {
        Console.WriteLine("BuildAPK · " + ArtifactName("Tein Demo", 1));
    }
}
