module BuildApkShowcase
let artifactName (app: string) (build: int) =
    sprintf "%s-%d.apk" (app.ToLowerInvariant().Replace(" ", "-")) build
[<EntryPoint>]
let main _ =
    printfn "BuildAPK · %s" (artifactName "Tein Demo" 1)
    0
