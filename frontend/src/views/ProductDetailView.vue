<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { ChatLineRound, CircleCheck } from '@element-plus/icons-vue'
import MarkdownContent from '../components/MarkdownContent.vue'
import { INSURANCE_TYPES } from '../api/documents'
import { getProduct, type Product } from '../api/products'
import { createOrder, type Order } from '../api/orders'
import { productImage } from '../utils/productImages'

const route = useRoute()
const router = useRouter()

const product = ref<Product | null>(null)
const loading = ref(true)
const submitting = ref(false)
const formRef = ref<FormInstance>()
const createdOrder = ref<Order | null>(null)

const form = reactive({
  customer_name: '',
  phone: '',
  age: 30,
  gender: 'male' as 'male' | 'female',
  health_answers: {} as Record<string, 'yes' | 'no'>,
})

const rules: FormRules = {
  customer_name: [
    { required: true, message: '请填写投保人姓名', trigger: 'blur' },
    { min: 2, max: 50, message: '姓名长度应为 2-50 个字符', trigger: 'blur' },
  ],
  phone: [
    { required: true, message: '请填写手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' },
  ],
  age: [{ required: true, message: '请填写年龄', trigger: 'blur' }],
  gender: [{ required: true, message: '请选择性别', trigger: 'change' }],
}

const healthAnswered = computed(() => {
  if (!product.value?.needs_health_declaration) {
    return true
  }
  return product.value.health_questions.every((question) => form.health_answers[question])
})

onMounted(async () => {
  try {
    product.value = await getProduct(Number(route.params.id))
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '商品加载失败')
    void router.replace('/shop')
  } finally {
    loading.value = false
  }
})

function typeLabel(value: string): string {
  return INSURANCE_TYPES.find((item) => item.value === value)?.label ?? value
}

async function submitOrder(): Promise<void> {
  if (!product.value) {
    return
  }
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) {
    return
  }
  if (!healthAnswered.value) {
    ElMessage.warning('请完成全部健康告知')
    return
  }

  submitting.value = true
  try {
    createdOrder.value = await createOrder({
      product_id: product.value.id,
      customer_name: form.customer_name,
      phone: form.phone,
      age: form.age,
      gender: form.gender,
      health_answers: product.value.needs_health_declaration
        ? product.value.health_questions.map((question) => ({
            question,
            answer: form.health_answers[question],
          }))
        : [],
    })
    ElMessage.success('投保意向已提交')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '提交失败')
  } finally {
    submitting.value = false
  }
}

function askAi(): void {
  if (product.value) {
    void router.push({ path: '/chat', query: { ask: `介绍一下${product.value.name}` } })
  }
}
</script>

<template>
  <div v-loading="loading" class="product-detail-page">
    <template v-if="product">
      <header class="detail-header">
        <el-button text @click="router.push('/shop')">← 返回商城</el-button>
        <el-tag type="warning" effect="plain" size="small">演示数据 · 非真实产品</el-tag>
      </header>

      <div class="detail-layout">
        <section class="detail-main">
          <div class="detail-title">
            <el-tag effect="plain">{{ typeLabel(product.insurance_type) }}</el-tag>
            <h1>{{ product.name }}</h1>
            <p class="detail-slogan">{{ product.slogan }}</p>
          </div>

          <img
            class="detail-cover"
            :src="productImage(product.insurance_type)"
            :alt="`${product.name}插图`"
          />

          <div class="panel">
            <h3 class="panel-title">保障责任</h3>
            <div class="coverage-list">
              <div v-for="item in product.coverage_items" :key="item.name" class="coverage-item">
                <div class="coverage-dot" />
                <div>
                  <div class="coverage-name">{{ item.name }}</div>
                  <div class="coverage-desc">{{ item.description }}</div>
                </div>
              </div>
            </div>
          </div>

          <div class="panel">
            <h3 class="panel-title">产品介绍</h3>
            <MarkdownContent :content="product.description" />
          </div>

          <div class="panel clause-panel">
            <h3 class="panel-title">条款信息</h3>
            <div class="clause-meta">
              <span>条款编号：{{ product.clause_no || '—' }}</span>
              <span>版本：{{ product.clause_version || '—' }}</span>
            </div>
            <p class="clause-hint">条款全文可在「AI保险助手」中咨询，或前往「资料管理」查看已入库条款。</p>
          </div>
        </section>

        <aside class="purchase-panel">
          <div class="panel purchase-card">
            <div class="purchase-price">
              <small>¥</small>{{ product.price_yearly.toFixed(0) }}<span class="price-unit">起/年</span>
            </div>
            <p class="purchase-price-hint">按 10 万保额示例测算</p>

            <template v-if="!createdOrder">
              <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
                <el-form-item label="投保人姓名" prop="customer_name">
                  <el-input v-model="form.customer_name" placeholder="请输入真实姓名" />
                </el-form-item>
                <el-form-item label="手机号" prop="phone">
                  <el-input v-model="form.phone" placeholder="用于接收投保信息" maxlength="11" />
                </el-form-item>
                <div class="form-row">
                  <el-form-item label="年龄" prop="age" class="form-row-item">
                    <el-input-number v-model="form.age" :min="18" :max="70" controls-position="right" />
                  </el-form-item>
                  <el-form-item label="性别" prop="gender" class="form-row-item">
                    <el-radio-group v-model="form.gender">
                      <el-radio value="male">男</el-radio>
                      <el-radio value="female">女</el-radio>
                    </el-radio-group>
                  </el-form-item>
                </div>

                <template v-if="product.needs_health_declaration">
                  <el-divider content-position="left">健康告知</el-divider>
                  <div class="health-question" v-for="question in product.health_questions" :key="question">
                    <p class="health-question-text">{{ question }}</p>
                    <el-radio-group v-model="form.health_answers[question]">
                      <el-radio value="no">否</el-radio>
                      <el-radio value="yes">是</el-radio>
                    </el-radio-group>
                  </div>
                  <el-alert
                    type="info"
                    :closable="false"
                    show-icon
                    title="请如实告知健康状况。如有异常项，将转人工核保跟进，最终结论以保险公司核保为准。"
                    class="health-tip"
                  />
                </template>

                <el-button
                  type="primary"
                  class="submit-button"
                  :loading="submitting"
                  :disabled="!healthAnswered"
                  @click="submitOrder"
                >
                  提交投保意向
                </el-button>
              </el-form>
            </template>

            <div v-else class="order-success">
              <el-icon class="success-icon"><CircleCheck /></el-icon>
              <h3>投保意向已提交</h3>
              <p class="order-no">订单号：{{ createdOrder.order_no }}</p>
              <el-alert
                v-if="createdOrder.needs_review"
                type="warning"
                :closable="false"
                title="您有健康告知异常项，已转人工核保跟进，正式核保结论以保险公司为准。"
                class="health-tip"
              />
              <p class="muted">演示流程：本订单仅用于功能演示，不构成真实保险合同。</p>
              <el-button type="primary" @click="router.push('/orders')">查看我的订单</el-button>
            </div>

            <el-button class="ask-ai-button" text :icon="ChatLineRound" @click="askAi">
              AI 咨询这款产品
            </el-button>
          </div>
        </aside>
      </div>
    </template>
  </div>
</template>
