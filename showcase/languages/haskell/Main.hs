module Main where
artifactName :: String -> Int -> String
artifactName app build = app ++ "-" ++ show build ++ ".apk"
main :: IO ()
main = putStrLn ("BuildAPK · " ++ artifactName "Tein-Demo" 1)
