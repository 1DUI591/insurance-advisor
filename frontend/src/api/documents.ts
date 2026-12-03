import { request } from './http'

export interface DocumentItem {
  id: number
  filename: string
  file_type: string
  insurance_type: string
  product_name: string
  clause_no: string
  clause_version: string
  effective_date: string | null
  is_active: boolean
  status: string
  error_message: string | null
  parent_chunk_count: number
  created_at: string
}

export const INSURANCE_TYPES = [
  { value: 'life', label: '寿险' },
  { value: 'critical', label: '重疾' },
  { value: 'medical', label: '医疗' },
  { value: 'accident', label: '意外' },
] as const

export function listDocuments(): Promise<DocumentItem[]> {
  return request<DocumentItem[]>('/api/documents')
}

export function uploadDocument(payload: FormData): Promise<DocumentItem> {
  return request<DocumentItem>('/api/documents', { method: 'POST', body: payload })
}

export function deleteDocument(id: number): Promise<{ id: number }> {
  return request<{ id: number }>(`/api/documents/${id}`, { method: 'DELETE' })
}
