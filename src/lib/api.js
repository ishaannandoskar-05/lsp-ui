const BASE_URL = import.meta.env.VITE_API_URL || '/api'
const TOKEN_STORAGE_KEY = 'loanease_access_token'

function readStoredToken() {
  try {
    return window.sessionStorage.getItem(TOKEN_STORAGE_KEY) || null
  } catch {
    return null
  }
}

let accessToken = typeof window !== 'undefined' ? readStoredToken() : null

export function setAccessToken(token) {
  accessToken = token || null
  try {
    if (accessToken) window.sessionStorage.setItem(TOKEN_STORAGE_KEY, accessToken)
    else window.sessionStorage.removeItem(TOKEN_STORAGE_KEY)
  } catch {
    // Ignore storage errors in restricted browsing modes.
  }
}

export function getAccessToken() {
  return accessToken
}

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'NETWORK_ERROR', details = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export async function request(path, { method = 'GET', body, auth = false } = {}) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`

  let response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Could not reach the server. Please check your connection and try again.', {
      code: 'NETWORK_ERROR',
    })
  }

  let payload = null
  const text = await response.text()
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = null
    }
  }

  if (!response.ok) {
    throw new ApiError(payload?.message || `Request failed (${response.status}).`, {
      status: response.status,
      code: payload?.error?.code || 'HTTP_ERROR',
      details: payload?.error?.details ?? null,
    })
  }

  return payload
}

export const authApi = {
  signup: (payload) => request('/auth/signup', { method: 'POST', body: payload }),
  login: (payload) => request('/auth/login', { method: 'POST', body: payload }),
  me: () => request('/auth/me', { auth: true }),
  updateProfile: (payload) => request('/auth/me', { method: 'PATCH', body: payload, auth: true }),
  logout: () => request('/auth/logout', { method: 'POST', auth: true }),
}

export const productsApi = {
  list: () => request('/products'),
}

export const applicationsApi = {
  create: (payload) => request('/applications', { method: 'POST', body: payload, auth: true }),
  list: () => request('/applications', { auth: true }),
  get: (applicationNo) => request(`/applications/${encodeURIComponent(applicationNo)}`, { auth: true }),
  update: (applicationNo, payload) =>
    request(`/applications/${encodeURIComponent(applicationNo)}`, {
      method: 'PATCH',
      body: payload,
      auth: true,
    }),
}

export const health = () => request('/health')
