fn artifact_name(app: &str, build: u32) -> String {
    format!("{}-{}.apk", app.to_lowercase().replace(' ', "-"), build)
}
fn main() { println!("BuildAPK · {}", artifact_name("Tein Demo", 1)); }
