<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Promotion } from '@element-plus/icons-vue'
import MarkdownContent from '../components/MarkdownContent.vue'
import SourceCard from '../components/SourceCard.vue'
import ThinkingCollapse from '../components/ThinkingCollapse.vue'
import { useChatStore } from '../stores/chat'

const store = useChatStore()
const route = useRoute()
const router = useRouter()

const input = ref('')
const messagesRef = ref<HTMLElement | null>(null)

const examples = [
  { title: '条款解读', text: '重疾险的等待期是多久？' },
  { title: '保费测算', text: '30 岁男性买 50 万保额重疾险多少钱？' },
  { title: '理赔流程', text: '理赔需要准备哪些材料？' },
  { title: '投保核保', text: '糖尿病患者投保有什么要求？' },
]

const lastMessageKey = computed(() => {
  const last = store.messages[store.messages.length - 1]
  return last ? `${store.messages.length}-${last.content.length}` : ''
})

watch(lastMessageKey, async () => {
  await scrollToBottom()
})

watch(
  () => store.authExpired,
  (expired) => {
    if (expired) {
      store.authExpired = false
      void router.replace({ path: '/login', query: { redirect: route.fullPath } })
    }
  },
)

onMounted(async () => {
  const ask = route.query.ask
  if (typeof ask === 'string' && ask.trim()) {
    await router.replace({ path: '/chat' })
    if (!store.sending) {
      store.newSession()
      await store.send(ask.trim())
    }
  }
})

async function scrollToBottom(): Promise<void> {
  await nextTick()
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  }
}

async function handleSend(): Promise<void> {
  const question = input.value.trim()
  if (!question || store.sending) {
    return
  }
  input.value = ''
  await store.send(question)
}

function handleKeydown(event: KeyboardEvent): void {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    void handleSend()
  }
}

function useExample(text: string): void {
  input.value = text
  void handleSend()
}
</script>

<template>
  <div class="chat-page">
    <div ref="messagesRef" class="message-scroll">
      <div class="message-column">
        <div v-if="!store.messages.length" class="chat-empty">
          <div class="chat-empty-logo">保</div>
          <h1>您好，我是保险顾问助手</h1>
          <p>可以帮您解读条款、对比产品、了解理赔与核保规则，也可以测算保费。</p>
          <div class="example-grid">
            <button
              v-for="example in examples"
              :key="example.title"
              type="button"
              class="example-card"
              @click="useExample(example.text)"
            >
              <span class="example-title">{{ example.title }}</span>
              <span class="example-text">{{ example.text }}</span>
            </button>
          </div>
        </div>

        <div
          v-for="(message, index) in store.messages"
          :key="index"
          class="message-row"
          :class="message.role"
        >
          <div v-if="message.role === 'assistant'" class="avatar ai-avatar">保</div>

          <div class="message-body">
            <template v-if="message.role === 'user'">
              <div class="user-bubble">{{ message.content }}</div>
            </template>
            <template v-else>
              <ThinkingCollapse :steps="message.thinking" :running="!!message.streaming" />
              <div v-if="message.streaming && !message.content" class="organizing-row">
                <span class="organizing-dots"><i /><i /><i /></span>
                <span>正在整理回答</span>
              </div>
              <MarkdownContent v-if="message.content" :content="message.content" />
              <span v-if="message.streaming && message.content" class="typing-cursor">▍</span>
              <el-tag
                v-if="message.compliance && message.compliance.status !== 'passed'"
                type="warning"
                size="small"
                class="compliance-tag"
              >
                {{ message.compliance.status === 'blocked' ? '已合规拦截' : '已合规改写' }}
              </el-tag>
              <div v-if="message.sources.length" class="sources-block">
                <div class="sources-title">引用条款</div>
                <SourceCard
                  v-for="(source, sourceIndex) in message.sources"
                  :key="sourceIndex"
                  :source="source"
                />
              </div>
            </template>
          </div>

          <div v-if="message.role === 'user'" class="avatar user-avatar">我</div>
        </div>
      </div>
    </div>

    <div class="composer-outer">
      <div class="composer-box">
        <el-input
          v-model="input"
          type="textarea"
          :autosize="{ minRows: 1, maxRows: 5 }"
          resize="none"
          placeholder="给保险顾问发送消息…（Enter 发送，Shift+Enter 换行）"
          @keydown="handleKeydown"
        />
        <el-button
          class="send-button"
          type="primary"
          circle
          :loading="store.sending"
          @click="handleSend"
        >
          <el-icon v-if="!store.sending"><Promotion /></el-icon>
        </el-button>
      </div>
      <p class="disclaimer">内容由 AI 生成，仅供参考，不构成投保建议；以保险条款与保险公司结论为准。</p>
    </div>
  </div>
</template>
