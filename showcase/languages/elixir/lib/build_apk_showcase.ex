defmodule BuildApkShowcase do
  def artifact_name(app, build) do
    slug = app |> String.downcase() |> String.replace(~r/[^a-z0-9]+/, "-")
    "#{slug}-#{build}.apk"
  end
end
IO.puts("BuildAPK · " <> BuildApkShowcase.artifact_name("Tein Demo", 1))
