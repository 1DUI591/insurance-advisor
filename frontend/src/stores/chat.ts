import { defineStore } from 'pinia'
import { reactive, ref } from 'vue'
import { listMessages, listSessions, type ChatSession } from '../api/sessions'
import { streamChat, type ComplianceResult, type SourceItem } from '../api/chat'
import { AuthError } from '../api/http'

export interface UiMessage {
  role: 'user' | 'assistant'
  content: string
  sources: SourceItem[]
  compliance?: ComplianceResult
  thinking: string[]
  streaming?: boolean
}

/** 打字机式渲染：服务端 token 先入队，按节奏逐字显示（DeepSeek 风格） */
let typewriterTimer: number | null = null
let typewriterQueue = ''

function stopTypewriter(): void {
  if (typewriterTimer !== null) {
    window.clearInterval(typewriterTimer)
    typewriterTimer = null
  }
}

function resetTypewriter(): void {
  stopTypewriter()
  typewriterQueue = ''
}

function appendToTypewriter(assistant: UiMessage, text: string): void {
  typewriterQueue += text
  if (typewriterTimer !== null) {
    return
  }
  typewriterTimer = window.setInterval(() => {
    if (!typewriterQueue) {
      stopTypewriter()
      return
    }
    const take = typewriterQueue.length > 80 ? 4 : 2
    assistant.content += typewriterQueue.slice(0, take)
    typewriterQueue = typewriterQueue.slice(take)
  }, 30)
}

async function waitForTypewriter(): Promise<void> {
  const deadline = Date.now() + 30_000
  while (typewriterQueue && Date.now() < deadline) {
    await new Promise((resolve) => window.setTimeout(resolve, 40))
  }
}

export const useChatStore = defineStore('chat', () => {
  const sessions = ref<ChatSession[]>([])
  const currentSessionId = ref<number | null>(null)
  const messages = ref<UiMessage[]>([])
  const sending = ref(false)
  const nodeLabel = ref('')
  const authExpired = ref(false)

  async function loadSessions(): Promise<void> {
    sessions.value = await listSessions()
  }

  function newSession(): void {
    resetTypewriter()
    currentSessionId.value = null
    messages.value = []
    nodeLabel.value = ''
  }

  async function selectSession(id: number): Promise<void> {
    if (sending.value) {
      return
    }
    currentSessionId.value = id
    const history = await listMessages(id)
    messages.value = history.map((message) => ({
      role: message.role,
      content: message.content,
      sources: message.sources ?? [],
      compliance:
        (message.compliance_result as unknown as ComplianceResult | null) ?? undefined,
      thinking: [],
    }))
  }

  async function send(question: string): Promise<void> {
    sending.value = true
    authExpired.value = false
    messages.value.push({ role: 'user', content: question, sources: [], thinking: [] })
    // 必须是 reactive：打字机定时器直接修改 content 才能触发渲染
    const assistant = reactive<UiMessage>({
      role: 'assistant',
      content: '',
      sources: [],
      thinking: [],
      streaming: true,
    })
    messages.value.push(assistant)

    try {
      for await (const event of streamChat(currentSessionId.value, question)) {
        if (event.type === 'session') {
          currentSessionId.value = event.session_id
        } else if (event.type === 'node') {
          nodeLabel.value = event.name
          if (assistant.thinking[assistant.thinking.length - 1] !== event.name) {
            assistant.thinking.push(event.name)
          }
        } else if (event.type === 'token') {
          appendToTypewriter(assistant, event.content)
        } else if (event.type === 'replace') {
          // 合规改写/拦截后的最终内容：立即替换，跳过打字机
          resetTypewriter()
          assistant.content = event.content
        } else if (event.type === 'sources') {
          assistant.sources = event.items
        } else if (event.type === 'done') {
          assistant.compliance = event.compliance
        } else if (event.type === 'error') {
          resetTypewriter()
          assistant.content = event.message
        }
      }
    } catch (error) {
      resetTypewriter()
      if (error instanceof AuthError) {
        authExpired.value = true
      }
      assistant.content = error instanceof Error ? error.message : '对话失败，请稍后重试'
    } finally {
      // 服务端结束后继续逐字展示剩余内容，再结束流式状态
      await waitForTypewriter()
      resetTypewriter()
      assistant.streaming = false
      sending.value = false
      nodeLabel.value = ''
      try {
        await loadSessions()
      } catch {
        // 会话列表刷新失败不影响当前对话
      }
    }
  }

  return {
    sessions,
    currentSessionId,
    messages,
    sending,
    nodeLabel,
    authExpired,
    loadSessions,
    newSession,
    selectSession,
    send,
  }
})
