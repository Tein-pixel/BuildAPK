def artifact_name(app : String, build : Int32) : String
  slug = app.downcase.gsub(/[^a-z0-9]+/, "-")
  "#{slug}-#{build}.apk"
end
puts "BuildAPK · #{artifact_name("Tein Demo", 1)}"
