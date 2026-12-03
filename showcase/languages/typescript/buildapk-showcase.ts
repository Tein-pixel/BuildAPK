type BuildResult = { app: string; build: number; status: 'success' | 'failed' };
function artifactName(result: BuildResult): string {
  const slug = result.app.toLowerCase().replace(/[^a-z0-9]+/g, '-');
  return `${slug}-${result.build}.apk`;
}
const result: BuildResult = { app: 'Tein Demo', build: 1, status: 'success' };
console.log(artifactName(result));
