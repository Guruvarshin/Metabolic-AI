'use client'

import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { onAuthStateChanged, signOut } from 'firebase/auth'
import { auth } from '@/lib/firebase'
import { api, setAuthToken } from '@/lib/api'
import { withToast } from '@/lib/toast-utils'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [session, setSession] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!auth) {
      setLoading(false)
      return undefined
    }
    return onAuthStateChanged(auth, async (firebaseUser) => {
      setLoading(true)
      try {
        if (!firebaseUser) {
          setAuthToken(null)
          setUser(null)
          setSession(null)
          return
        }
        const token = await firebaseUser.getIdToken(true)
        setAuthToken(token)
        const backendSession = await withToast(api.session(), {
          loading: 'Verifying secure session...',
          success: 'Session ready',
          error: 'Could not verify session'
        })
        setUser(firebaseUser)
        setSession(backendSession)
      } finally {
        setLoading(false)
      }
    })
  }, [])

  const value = useMemo(() => ({
    user,
    session,
    loading,
    refreshSession: async () => {
      const token = await auth?.currentUser?.getIdToken(true)
      if (token) setAuthToken(token)
      const refreshed = await api.session()
      setSession(refreshed)
      return refreshed
    },
    logout: async () => {
      setAuthToken(null)
      setUser(null)
      setSession(null)
      if (auth) await signOut(auth)
    }
  }), [user, session, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
