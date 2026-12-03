<script lang="ts">
  let appName = 'BuildAPK'
  let buildNumber = 1
  $: label = `${appName} · build #${buildNumber}`
</script>
<section aria-label="Build status">
  <strong>{label}</strong>
  <span>Ready to build</span>
</section>
