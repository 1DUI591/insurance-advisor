<script setup lang="ts">
import { computed, ref } from 'vue'
import { ArrowDown, ArrowRight } from '@element-plus/icons-vue'
import { NODE_LABELS } from '../api/chat'

const props = defineProps<{ steps: string[]; running: boolean }>()
const expanded = ref(false)

const label = computed(() => {
  if (props.running) {
    const current = props.steps[props.steps.length - 1]
    return current ? `思考中：${NODE_LABELS[current] || current}` : '思考中…'
  }
  return props.steps.length ? `已思考（${props.steps.length} 步）` : ''
})
</script>

<template>
  <div v-if="steps.length" class="thinking-block">
    <button class="thinking-toggle" type="button" @click="expanded = !expanded">
      <el-icon>
        <ArrowDown v-if="expanded" />
        <ArrowRight v-else />
      </el-icon>
      <span>{{ label }}</span>
    </button>
    <div v-if="expanded" class="thinking-steps">
      <div v-for="(step, index) in steps" :key="`${step}-${index}`" class="thinking-step">
        <span class="thinking-index">{{ index + 1 }}</span>
        <span>{{ NODE_LABELS[step] || step }}</span>
      </div>
    </div>
  </div>
</template>
