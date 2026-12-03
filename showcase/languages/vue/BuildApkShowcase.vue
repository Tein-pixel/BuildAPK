<template>
  <section class="build-status">
    <strong>{{ appName }}</strong>
    <span>Build #{{ buildNumber }} · {{ status }}</span>
  </section>
</template>
<script setup lang="ts">
import { ref } from 'vue'
const appName = ref('BuildAPK')
const buildNumber = ref(1)
const status = ref('Ready')
</script>
