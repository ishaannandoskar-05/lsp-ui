import { useEffect, useState } from 'react'
import { LOANS } from './data'
import { productsApi } from './api'

const CODE_TO_META = Object.fromEntries(LOANS.map((item) => [item.product_code, item]))
const TYPE_TO_ID = {
  HOME: 'home',
  VEHICLE: 'vehicle',
  LAP: 'lap',
  SME: 'business',
  PERSONAL: 'personal',
  EDUCATION: 'education',
}

function mergeProduct(product) {
  const meta = CODE_TO_META[product.product_code] || {}
  const id = meta.id || TYPE_TO_ID[product.product_type] || product.product_code.toLowerCase()
  return {
    ...meta,
    ...product,
    id,
    text: meta.text || `${product.is_secured ? 'Secured' : 'Unsecured'} loan starting at ${product.base_interest_rate}% p.a.`,
    docs: meta.docs || 'ID, address proof, income proof',
    icon: meta.icon || LOANS[0].icon,
  }
}

export function useProducts() {
  const [products, setProducts] = useState(LOANS)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    productsApi
      .list()
      .then((result) => {
        if (!active) return
        const rows = result?.data?.products
        if (Array.isArray(rows) && rows.length) {
          setProducts(rows.map(mergeProduct))
        }
      })
      .catch((err) => {
        if (active) setError(err?.message || 'Could not load loan products.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  return { products, loading, error }
}
