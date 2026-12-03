import { request } from './http'
import type { SourceItem } from './chat'

export interface ChatSession {
  id: number
  title: string
  created_at: string
  updated_at: string
}

export interface ChatMessage {
  id: number
  session_id: number
  role: 'user' | 'assistant'
  content: string
  sources: SourceItem[] | null
  compliance_result: Record<string, unknown> | null
  created_at: string
}

export function listSessions(): Promise<ChatSession[]> {
  return request<ChatSession[]>('/api/sessions')
}

export function createSession(title = '新会话'): Promise<ChatSession> {
  return request<ChatSession>('/api/sessions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title }),
  })
}

export function listMessages(sessionId: number): Promise<ChatMessage[]> {
  return request<ChatMessage[]>(`/api/sessions/${sessionId}/messages`)
}
