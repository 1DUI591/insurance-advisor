<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import Sidebar from './components/Sidebar.vue'
import { useAuthStore } from './stores/auth'

const route = useRoute()
const auth = useAuthStore()

const isPublic = computed(() => Boolean(route.meta.public))

onMounted(() => {
  void auth.restore()
})
</script>

<template>
  <div class="app-shell" :class="{ 'auth-shell': isPublic }">
    <template v-if="isPublic">
      <RouterView />
    </template>
    <template v-else>
      <Sidebar />
      <main class="app-main">
        <RouterView />
      </main>
    </template>
  </div>
</template>
