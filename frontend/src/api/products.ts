import { request } from './http'

export interface CoverageItem {
  name: string
  description: string
}

export interface Product {
  id: number
  insurance_type: string
  name: string
  clause_no: string
  clause_version: string
  slogan: string
  description: string
  coverage_items: CoverageItem[]
  health_questions: string[]
  tags: string[]
  price_yearly: number
  needs_health_declaration: boolean
  is_on_sale: boolean
  sort_order: number
}

export function listProducts(insuranceType?: string): Promise<Product[]> {
  const query = insuranceType ? `?insurance_type=${insuranceType}` : ''
  return request<Product[]>(`/api/products${query}`)
}

export function getProduct(productId: number): Promise<Product> {
  return request<Product>(`/api/products/${productId}`)
}
