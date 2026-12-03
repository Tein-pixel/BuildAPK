(ns build-apk-showcase.core
  (:require [clojure.string :as str]))

(defn artifact-name [app build]
  (str (str/replace (str/lower-case app) #" " "-")
       "-" build ".apk"))

(println (str "BuildAPK · " (artifact-name "Tein Demo" 1)))
