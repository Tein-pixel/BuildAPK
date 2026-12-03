import strutils
proc artifactName(app: string, build: int): string =
  app.toLowerAscii().replace(" ", "-") & "-" & $build & ".apk"
echo "BuildAPK · " & artifactName("Tein Demo", 1)
