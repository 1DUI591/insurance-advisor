<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ChatLineRound } from '@element-plus/icons-vue'
import { INSURANCE_TYPES } from '../api/documents'
import { listProducts, type Product } from '../api/products'
import { productImage, SHOP_HERO_IMAGE } from '../utils/productImages'

const router = useRouter()
const products = ref<Product[]>([])
const loading = ref(false)
const activeType = ref('all')

const filteredProducts = computed(() =>
  activeType.value === 'all'
    ? products.value
    : products.value.filter((item) => item.insurance_type === activeType.value),
)

async function refresh(): Promise<void> {
  loading.value = true
  try {
    products.value = await listProducts()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '加载商品失败')
  } finally {
    loading.value = false
  }
}

onMounted(refresh)

function typeLabel(value: string): string {
  return INSURANCE_TYPES.find((item) => item.value === value)?.label ?? value
}

function viewDetail(product: Product): void {
  void router.push(`/shop/${product.id}`)
}

function askAi(product: Product): void {
  void router.push({ path: '/chat', query: { ask: `介绍一下${product.name}` } })
}
</script>

<template>
  <div class="products-page">
    <header class="page-header">
      <div>
        <h1>保险商城</h1>
        <p>精选保障方案，支持在线投保意向登记与 AI 咨询</p>
      </div>
      <el-tag type="warning" effect="plain">演示数据 · 非真实产品</el-tag>
    </header>

    <section class="shop-hero">
      <div class="shop-hero-copy">
        <h2>为家人挑一份安心保障</h2>
        <p>条款可查 · 保费可测算 ·「AI保险助手」一对一解答</p>
      </div>
      <img :src="SHOP_HERO_IMAGE" alt="保险商城插图" />
    </section>

    <el-radio-group v-model="activeType" class="type-filter">
      <el-radio-button value="all">全部</el-radio-button>
      <el-radio-button v-for="item in INSURANCE_TYPES" :key="item.value" :value="item.value">
        {{ item.label }}
      </el-radio-button>
    </el-radio-group>

    <div v-loading="loading" class="product-grid">
      <article v-for="product in filteredProducts" :key="product.id" class="product-card">
        <div class="product-cover">
          <img :src="productImage(product.insurance_type)" :alt="`${product.name}插图`" />
        </div>
        <div class="product-card-top">
          <el-tag size="small" effect="plain">{{ typeLabel(product.insurance_type) }}</el-tag>
          <span class="product-price">
            <small>¥</small>{{ product.price_yearly.toFixed(0) }}<span class="price-unit">起/年</span>
          </span>
        </div>
        <h2 class="product-name">{{ product.name }}</h2>
        <p class="product-slogan">{{ product.slogan }}</p>
        <div class="product-tags">
          <el-tag v-for="tag in product.tags" :key="tag" size="small" type="info">{{ tag }}</el-tag>
        </div>
        <p class="product-price-hint">按 10 万保额示例测算，实际保费以保险公司报价为准</p>
        <div class="product-actions">
          <el-button @click="viewDetail(product)">查看详情</el-button>
          <el-button type="primary" :icon="ChatLineRound" @click="askAi(product)">AI 咨询</el-button>
        </div>
      </article>
      <el-empty v-if="!loading && !filteredProducts.length" description="暂无商品" />
    </div>
  </div>
</template>
