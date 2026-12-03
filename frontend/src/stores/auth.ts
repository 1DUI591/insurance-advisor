import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import {
  fetchMe,
  login as apiLogin,
  register as apiRegister,
  type AuthUser,
  type TokenResponse,
} from '../api/auth'
import { clearToken, getToken, setToken } from '../api/http'
import { useChatStore } from './chat'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(getToken())
  const user = ref<AuthUser | null>(null)
  const restored = ref(false)

  const isAuthenticated = computed(() => Boolean(token.value))
  const displayName = computed(() => user.value?.username ?? '')

  function apply(response: TokenResponse): void {
    token.value = response.access_token
    setToken(response.access_token)
    user.value = response.user
  }

  async function login(username: string, password: string): Promise<void> {
    apply(await apiLogin(username, password))
  }

  async function register(username: string, password: string): Promise<void> {
    apply(await apiRegister(username, password))
  }

  async function restore(): Promise<void> {
    if (restored.value) {
      return
    }
    restored.value = true
    if (!token.value) {
      return
    }
    try {
      user.value = await fetchMe()
    } catch {
      logout()
    }
  }

  function logout(): void {
    token.value = ''
    user.value = null
    clearToken()
    const chat = useChatStore()
    chat.sessions = []
    chat.newSession()
  }

  return { token, user, isAuthenticated, displayName, login, register, restore, logout }
})
