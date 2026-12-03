import { authHeaders, AuthError, clearToken } from './http'

export interface SourceItem {
  document_id: number
  parent_chunk_id: number
  product_name: string
  clause_no: string
  clause_version: string
  effective_date: string
  heading: string
  content: string
}

export interface ComplianceResult {
  status: 'passed' | 'rewritten' | 'blocked' | string
  hits: string[]
  reason: string
}

export type StreamEvent =
  | { type: 'session'; session_id: number }
  | { type: 'node'; name: string }
  | { type: 'token'; content: string }
  | { type: 'replace'; content: string }
  | { type: 'sources'; items: SourceItem[] }
  | { type: 'done'; message_id: number; session_id: number; compliance: ComplianceResult }
  | { type: 'error'; message: string }

export const NODE_LABELS: Record<string, string> = {
  preprocess: '理解问题',
  clause_query: '检索条款',
  claims: '生成理赔指引',
  underwriting: '查询核保规则',
  product_compare: '对比产品',
  product_advice: '产品咨询与测算',
  chitchat: '寒暄应答',
  unknown: '兜底处理',
  compliance: '合规校验',
  summary: '整理回答',
}

export async function* streamChat(
  sessionId: number | null,
  question: string,
): AsyncGenerator<StreamEvent> {
  const resp = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify({ session_id: sessionId, question }),
  })
  if (resp.status === 401) {
    clearToken()
    throw new AuthError('登录已过期，请重新登录')
  }
  if (!resp.ok || !resp.body) {
    throw new Error(`对话请求失败（HTTP ${resp.status}）`)
  }

  const reader = resp.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) {
      break
    }
    buffer += decoder.decode(value, { stream: true })
    const chunks = buffer.split('\n\n')
    buffer = chunks.pop() ?? ''
    for (const chunk of chunks) {
      const dataLine = chunk.split('\n').find((line) => line.startsWith('data: '))
      if (!dataLine) {
        continue
      }
      yield JSON.parse(dataLine.slice(6)) as StreamEvent
    }
  }
}
