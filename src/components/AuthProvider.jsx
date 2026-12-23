import { useCallback, useEffect, useMemo, useState } from 'react'
import { AuthContext } from '../lib/authContext'
import { authApi, getAccessToken, setAccessToken } from '../lib/api'

export default function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(() => getAccessToken())
  const [initializing, setInitializing] = useState(() => Boolean(getAccessToken()))

  useEffect(() => {
    const existingToken = getAccessToken()
    if (!existingToken) {
      return
    }
    let active = true
    authApi
      .me()
      .then((me) => {
        if (!active) return
        setToken(existingToken)
        setUser(me.data.user)
      })
      .catch((err) => {
        if (!active) return
        if (err?.status === 401 || err?.status === 403) {
          setAccessToken(null)
          setToken(null)
          setUser(null)
        }
      })
      .finally(() => {
        if (active) setInitializing(false)
      })
    return () => {
      active = false
    }
  }, [])

  const login = useCallback(async ({ email, password }) => {
    const result = await authApi.login({ email, password })
    const accessToken = result.data.access_token
    setAccessToken(accessToken)
    try {
      const me = await authApi.me()
      setToken(accessToken)
      setUser(me.data.user)
      return me.data.user
    } catch (error) {
      setAccessToken(null)
      throw error
    }
  }, [])

  const register = useCallback(
    async (payload) => {
      await authApi.signup(payload)
      return login({ email: payload.email, password: payload.password })
    },
    [login],
  )

  const refreshUser = useCallback(async () => {
    if (!getAccessToken()) return null
    const me = await authApi.me()
    setUser(me.data.user)
    return me.data.user
  }, [])

  const updateProfile = useCallback(async (payload) => {
    const result = await authApi.updateProfile(payload)
    setUser(result.data.user)
    return result.data.user
  }, [])

  const logout = useCallback(async () => {
    try {
      if (getAccessToken()) await authApi.logout()
    } catch {
      // Token may already be expired or revoked; clear local state regardless.
    }
    setAccessToken(null)
    setToken(null)
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({
      user,
      token,
      initializing,
      isAuthenticated: Boolean(user),
      login,
      register,
      refreshUser,
      updateProfile,
      logout,
    }),
    [user, token, initializing, login, register, refreshUser, updateProfile, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
