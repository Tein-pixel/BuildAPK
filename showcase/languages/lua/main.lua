local function artifact_name(app, build)
  local slug = string.lower(app):gsub("[^%w]+", "-")
  return slug .. "-" .. tostring(build) .. ".apk"
end
print("BuildAPK · " .. artifact_name("Tein Demo", 1))
