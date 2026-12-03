#lang racket
(define (artifact-name app build)
  (format "~a-~a.apk" (string-replace (string-downcase app) " " "-") build))
(displayln (string-append "BuildAPK · " (artifact-name "Tein Demo" 1)))
