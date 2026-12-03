package main
import ("fmt"; "strings")
func artifactName(app string, build int) string {
    return fmt.Sprintf("%s-%d.apk", strings.ToLower(strings.ReplaceAll(app, " ", "-")), build)
}
func main() { fmt.Println("BuildAPK ·", artifactName("Tein Demo", 1)) }
