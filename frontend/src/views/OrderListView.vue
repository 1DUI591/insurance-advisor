<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { INSURANCE_TYPES } from '../api/documents'
import { listOrders, type Order } from '../api/orders'

const orders = ref<Order[]>([])
const loading = ref(false)

async function refresh(): Promise<void> {
  loading.value = true
  try {
    orders.value = await listOrders()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '加载订单失败')
  } finally {
    loading.value = false
  }
}

onMounted(refresh)

function typeLabel(value: string): string {
  return INSURANCE_TYPES.find((item) => item.value === value)?.label ?? value
}

function formatTime(value: string): string {
  return new Date(value).toLocaleString('zh-CN', { hour12: false })
}
</script>

<template>
  <div class="orders-page">
    <header class="page-header">
      <div>
        <h1>我的订单</h1>
        <p>投保意向记录（演示数据，不构成真实保险合同）</p>
      </div>
      <el-button :icon="Refresh" :loading="loading" @click="refresh">刷新</el-button>
    </header>

    <div class="panel">
      <el-table v-loading="loading" :data="orders" stripe>
        <el-table-column prop="order_no" label="订单号" min-width="190" />
        <el-table-column prop="product_name" label="商品" min-width="140" show-overflow-tooltip />
        <el-table-column label="险种" width="90">
          <template #default="{ row }">{{ typeLabel(row.insurance_type) }}</template>
        </el-table-column>
        <el-table-column prop="customer_name" label="投保人" width="100" />
        <el-table-column label="年缴保费" width="110">
          <template #default="{ row }">¥{{ row.amount.toFixed(0) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="130">
          <template #default="{ row }">
            <el-tag size="small" type="success">已提交</el-tag>
            <el-tag v-if="row.needs_review" size="small" type="warning" class="review-tag">
              转人工核保
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="提交时间" width="180">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && !orders.length" description="暂无订单，去保险商城看看吧" />
    </div>
  </div>
</template>
