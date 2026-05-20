'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { signInWithEmailAndPassword, signInWithPopup } from 'firebase/auth'
import { ArrowRight, Chrome } from 'lucide-react'
import toast from 'react-hot-toast'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { AppLogo } from '@/components/ui/app-logo'
import { Field, Input } from '@/components/ui/field'
import { api, setAuthToken } from '@/lib/api'
import { useAuth } from '@/lib/auth-context'
import { assertFirebaseConfigured, auth, googleProvider } from '@/lib/firebase'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

export default function LoginPage() {
  const { user, loading } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (loading || !user) return undefined
    let cancelled = false

    async function redirectExistingUser() {
      try {
        await api.getProfile()
        if (!cancelled) window.location.replace('/dashboard')
      } catch (error) {
        if (cancelled) return
        if (error.response?.status === 404) window.location.replace('/onboarding')
        else toast.error(getErrorMessage(error))
      }
    }

    redirectExistingUser()
    return () => {
      cancelled = true
    }
  }, [loading, user])

  async function finish(firebaseUser) {
    const token = await firebaseUser.getIdToken(true)
    setAuthToken(token)
    await withToast(api.session(), {
      loading: 'Verifying secure session...',
      success: 'Signed in',
      error: 'Sign in failed'
    })
    try {
      await api.getProfile()
      window.location.replace('/dashboard')
    } catch (error) {
      if (error.response?.status === 404) window.location.replace('/onboarding')
      else throw error
    }
  }

  async function handleEmail(event) {
    event.preventDefault()
    setSubmitting(true)
    try {
      assertFirebaseConfigured()
      const result = await signInWithEmailAndPassword(auth, email, password)
      await finish(result.user)
    } catch (error) {
      toast.error(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  async function handleGoogle() {
    setSubmitting(true)
    try {
      assertFirebaseConfigured()
      const result = await signInWithPopup(auth, googleProvider)
      await finish(result.user)
    } catch (error) {
      toast.error(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center px-4 py-8">
      <Card className="w-full max-w-md">
        <div className="mb-6">
          <AppLogo />
          <h1 className="mt-2 text-3xl font-bold text-ink">Sign in</h1>
          <p className="mt-2 text-sm text-slate-500">Continue to your nutrition dashboard.</p>
        </div>

        <form className="space-y-4" onSubmit={handleEmail}>
          <Field label="Email">
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </Field>
          <Field label="Password">
            <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </Field>
          <Button className="w-full" disabled={submitting}>
            Sign in <ArrowRight className="h-4 w-4" />
          </Button>
        </form>

        <div className="my-5 flex items-center gap-3 text-xs uppercase text-slate-400">
          <span className="h-px flex-1 bg-line" />
          or
          <span className="h-px flex-1 bg-line" />
        </div>

        <Button variant="secondary" className="w-full" onClick={handleGoogle} disabled={submitting}>
          <Chrome className="h-4 w-4" />
          Sign in with Google
        </Button>

        <p className="mt-6 text-center text-sm text-slate-500">
          New here? <Link className="font-semibold text-cobalt" href="/signup">Create an account</Link>
        </p>
      </Card>
    </main>
  )
}
