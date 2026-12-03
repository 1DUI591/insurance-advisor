const PRODUCT_IMAGES: Record<string, string> = {
  life: '/images/product-life.svg',
  critical: '/images/product-critical.svg',
  medical: '/images/product-medical.svg',
  accident: '/images/product-accident.svg',
}

export const SHOP_HERO_IMAGE = '/images/shop-hero.svg'

export function productImage(insuranceType: string): string {
  return PRODUCT_IMAGES[insuranceType] ?? PRODUCT_IMAGES.life
}
