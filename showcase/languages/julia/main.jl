function artifact_name(app::String, build::Int)
    slug = replace(lowercase(app), r"[^a-z0-9]+" => "-")
    return "$(slug)-$(build).apk"
end
println("BuildAPK · ", artifact_name("Tein Demo", 1))
