def artifact_name(app, build)
  slug = app.downcase.gsub(/[^a-z0-9]+/, "-").sub(/-$/, "")
  "#{slug}-#{build}.apk"
end
puts "BuildAPK · #{artifact_name('Tein Demo', 1)}"
