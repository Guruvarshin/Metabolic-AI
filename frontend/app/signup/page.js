'use client'

import Link from 'next/link'
import { useState } from 'react'
import { createUserWithEmailAndPassword, signInWithPopup, updateProfile } from 'firebase/auth'
import { ArrowRight, Chrome } from 'lucide-react'
import toast from 'react-hot-toast'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { AppLogo } from '@/components/ui/app-logo'
import { Field, Input } from '@/components/ui/field'
import { api, setAuthToken } from '@/lib/api'
import { assertFirebaseConfigured, auth, googleProvider } from '@/lib/firebase'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

export default function SignupPage() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function finish(firebaseUser) {
    const token = await firebaseUser.getIdToken(true)
    setAuthToken(token)
    await withToast(api.session(), {
      loading: 'Creating secure session...',
      success: 'Account ready',
      error: 'Could not create session'
    })
    window.location.replace('/onboarding')
  }

  async function handleEmail(event) {
    event.preventDefault()
    setSubmitting(true)
    try {
      assertFirebaseConfigured()
      const result = await createUserWithEmailAndPassword(auth, email, password)
      if (name) await updateProfile(result.user, { displayName: name })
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
          <h1 className="mt-2 text-3xl font-bold text-ink">Create account</h1>
          <p className="mt-2 text-sm text-slate-500">Start with a verified calorie plan.</p>
        </div>

        <form className="space-y-4" onSubmit={handleEmail}>
          <Field label="Name">
            <Input value={name} onChange={(e) => setName(e.target.value)} required />
          </Field>
          <Field label="Email">
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </Field>
          <Field label="Password">
            <Input type="password" minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} required />
          </Field>
          <Button className="w-full" disabled={submitting}>
            Create account <ArrowRight className="h-4 w-4" />
          </Button>
        </form>

        <div className="my-5 flex items-center gap-3 text-xs uppercase text-slate-400">
          <span className="h-px flex-1 bg-line" />
          or
          <span className="h-px flex-1 bg-line" />
        </div>

        <Button variant="secondary" className="w-full" onClick={handleGoogle} disabled={submitting}>
          <Chrome className="h-4 w-4" />
          Continue with Google
        </Button>

        <p className="mt-6 text-center text-sm text-slate-500">
          Already have an account? <Link className="font-semibold text-cobalt" href="/login">Sign in</Link>
        </p>
      </Card>
    </main>
  )
}
