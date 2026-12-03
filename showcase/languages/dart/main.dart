String artifactName(String app, int build) {
  final slug = app.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-');
  return '$slug-$build.apk';
}
void main() {
  print('BuildAPK · ${artifactName("Tein Demo", 1)}');
}
