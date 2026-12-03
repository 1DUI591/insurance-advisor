export interface ApiError {
  code: string
  message: string
}

export interface ApiResponse<T> {
  success: boolean
  data: T
  error: ApiError | null
}

const TOKEN_KEY = 'ia_token'

export function getToken(): string {
  return localStorage.getItem(TOKEN_KEY) ?? ''
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}

export function authHeaders(): Record<string, string> {
  const token = getToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

export class AuthError extends Error {}

export async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  const token = getToken()
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  const resp = await fetch(url, { ...init, headers })

  let body: ApiResponse<T>
  try {
    body = (await resp.json()) as ApiResponse<T>
  } catch {
    throw new Error(`请求失败（HTTP ${resp.status}）`)
  }

  if (resp.status === 401) {
    clearToken()
    throw new AuthError(body.error?.message || '登录已过期，请重新登录')
  }
  if (!resp.ok || !body.success) {
    throw new Error(body.error?.message || `请求失败（HTTP ${resp.status}）`)
  }
  return body.data
}
