<script setup lang="ts">
import type { SourceItem } from '../api/chat'

defineProps<{ source: SourceItem }>()
</script>

<template>
  <div class="source-card">
    <div class="source-header">
      <el-tag size="small" type="info">{{ source.product_name || '未知产品' }}</el-tag>
      <span class="source-meta">
        条款编号 {{ source.clause_no || '—' }} · {{ source.clause_version || '—' }}
      </span>
    </div>
    <div v-if="source.heading" class="source-heading">{{ source.heading }}</div>
    <div class="source-content">{{ source.content }}</div>
  </div>
</template>
