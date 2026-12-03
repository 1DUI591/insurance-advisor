import { request } from './http'

export interface HealthAnswer {
  question: string
  answer: 'yes' | 'no'
}

export interface CreateOrderPayload {
  product_id: number
  customer_name: string
  phone: string
  age: number
  gender: 'male' | 'female'
  health_answers: HealthAnswer[]
}

export interface Order {
  id: number
  order_no: string
  product_id: number
  product_name: string
  insurance_type: string
  customer_name: string
  phone: string
  age: number
  gender: string
  health_answers: HealthAnswer[]
  needs_review: boolean
  amount: number
  status: string
  created_at: string
}

export function createOrder(payload: CreateOrderPayload): Promise<Order> {
  return request<Order>('/api/orders', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function listOrders(): Promise<Order[]> {
  return request<Order[]>('/api/orders')
}
