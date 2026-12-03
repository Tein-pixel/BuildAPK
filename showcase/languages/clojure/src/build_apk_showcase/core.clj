(ns build-apk-showcase.core)
(defn artifact-name [app build]
  (str (clojure.string/replace (clojure.string/lower-case app) #" " "-")
       "-" build ".apk"))
(println (str "BuildAPK · " (artifact-name "Tein Demo" 1)))
