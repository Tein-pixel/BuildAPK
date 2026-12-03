let artifact_name app build =
  let slug = String.lowercase_ascii app |> String.map (fun c -> if c = ' ' then '-' else c) in
  Printf.sprintf "%s-%d.apk" slug build
let () = Printf.printf "BuildAPK · %s\n" (artifact_name "Tein Demo" 1)
