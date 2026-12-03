'use strict';
function artifactName(app, build) {
  return app.toLowerCase().replace(/[^a-z0-9]+/g, '-') + '-' + build + '.apk';
}
console.log('BuildAPK · ' + artifactName('Tein Demo', 1));
