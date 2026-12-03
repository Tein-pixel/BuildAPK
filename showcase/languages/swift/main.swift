import Foundation
func artifactName(app: String, build: Int) -> String {
    let slug = app.lowercased().replacingOccurrences(of: "[^a-z0-9]+", with: "-", options: .regularExpression)
    return "\(slug)-\(build).apk"
}
print("BuildAPK · " + artifactName(app: "Tein Demo", build: 1))
