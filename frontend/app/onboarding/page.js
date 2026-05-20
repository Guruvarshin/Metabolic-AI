'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import { CheckCircle2, LogOut } from 'lucide-react'
import toast from 'react-hot-toast'

import ProtectedRoute from '@/components/protected-route'
import { AppLogo } from '@/components/ui/app-logo'
import { Button } from '@/components/ui/button'
import { Card, StatCard } from '@/components/ui/card'
import { Field, Input, Select } from '@/components/ui/field'
import { api } from '@/lib/api'
import { useAuth } from '@/lib/auth-context'
import { toCm, toKg } from '@/lib/utils'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

const phases = [
  { value: 'healthy', label: 'Healthy', detail: 'Sustainable deficit' },
  { value: 'fast', label: 'Fast', detail: 'More assertive target' },
  { value: 'express', label: 'Express', detail: 'Aggressive and needs caution' }
]

export default function OnboardingPage() {
  return (
    <ProtectedRoute>
      <OnboardingForm />
    </ProtectedRoute>
  )
}

function OnboardingForm() {
  const router = useRouter()
  const { user, logout } = useAuth()
  const [submitting, setSubmitting] = useState(false)
  const [signingOut, setSigningOut] = useState(false)
  const [checkingProfile, setCheckingProfile] = useState(true)
  const [heightUnit, setHeightUnit] = useState('cm')
  const [weightUnit, setWeightUnit] = useState('kg')
  const [form, setForm] = useState({
    name: user?.displayName || '',
    age: '',
    gender: 'other',
    height: '',
    weight: '',
    target_weight: '',
    activity_level: 'moderate',
    wake_time: '07:00',
    sleep_time: '23:00',
    diet_preference: 'omnivore',
    allergies: '',
    intermittent_fasting: 'none',
    weight_loss_phase: 'healthy'
  })

  const preview = useMemo(() => phases.find((phase) => phase.value === form.weight_loss_phase), [form.weight_loss_phase])

  useEffect(() => {
    let cancelled = false

    async function redirectIfProfileExists() {
      try {
        await api.getProfile()
        if (!cancelled) router.replace('/dashboard')
      } catch (error) {
        if (cancelled) return
        if (error.response?.status !== 404) toast.error(getErrorMessage(error))
      } finally {
        if (!cancelled) setCheckingProfile(false)
      }
    }

    redirectIfProfileExists()
    return () => {
      cancelled = true
    }
  }, [router])

  function update(key, value) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  async function handleSignOut() {
    if (signingOut) return
    setSigningOut(true)
    try {
      await withToast(logout(), {
        loading: 'Signing out...',
        success: 'Signed out',
        error: 'Could not sign out'
      })
      window.location.replace('/login')
    } catch (error) {
      setSigningOut(false)
      toast.error(getErrorMessage(error))
    }
  }

  async function submit(event) {
    event.preventDefault()
    setSubmitting(true)
    try {
      const payload = {
        name: form.name,
        age: Number(form.age),
        gender: form.gender,
        height_cm: toCm(form.height, heightUnit),
        weight_kg: toKg(form.weight, weightUnit),
        target_weight_kg: toKg(form.target_weight, weightUnit),
        activity_level: form.activity_level,
        wake_time: form.wake_time,
        sleep_time: form.sleep_time,
        diet_preference: form.diet_preference,
        allergies: form.allergies.split(',').map((item) => item.trim()).filter(Boolean),
        intermittent_fasting: form.intermittent_fasting,
        weight_loss_phase: form.weight_loss_phase
      }
      await withToast(api.createPlan(payload), {
        loading: 'Generating your plan...',
        success: 'Plan created',
        error: 'Could not create plan'
      })
      router.replace('/dashboard')
    } catch (error) {
      toast.error(getErrorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  if (checkingProfile) {
    return <main className="flex min-h-screen items-center justify-center text-sm text-slate-600">Checking your profile</main>
  }

  return (
    <main className="mx-auto min-h-screen max-w-6xl px-4 py-8">
      <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
        <div>
          <AppLogo />
          <h1 className="mt-2 text-4xl font-bold text-ink">Build your calorie plan</h1>
          <p className="mt-2 max-w-2xl text-slate-600">
            Targets are calculated deterministically from your profile. AI only writes the explanation.
          </p>
        </div>
        <Button type="button" variant="secondary" onClick={handleSignOut} disabled={signingOut}>
          <LogOut className="h-4 w-4" />
          {signingOut ? 'Signing out' : 'Sign out'}
        </Button>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        <Card>
          <form className="grid gap-5" onSubmit={submit}>
            <div className="grid gap-4 md:grid-cols-3">
              <Field label="Name">
                <Input value={form.name} onChange={(e) => update('name', e.target.value)} required />
              </Field>
              <Field label="Age">
                <Input type="number" min="13" max="100" value={form.age} onChange={(e) => update('age', e.target.value)} required />
              </Field>
              <Field label="Gender">
                <Select value={form.gender} onChange={(e) => update('gender', e.target.value)}>
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="other">Other</option>
                </Select>
              </Field>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <Field label="Height">
                <div className="grid grid-cols-[1fr_110px] gap-2">
                  <Input type="number" value={form.height} onChange={(e) => update('height', e.target.value)} required />
                  <Select value={heightUnit} onChange={(e) => setHeightUnit(e.target.value)}>
                    <option value="cm">cm</option>
                    <option value="in">inches</option>
                  </Select>
                </div>
              </Field>
              <Field label="Current weight">
                <Input type="number" value={form.weight} onChange={(e) => update('weight', e.target.value)} required />
              </Field>
              <Field label="Target weight">
                <div className="grid grid-cols-[1fr_90px] gap-2">
                  <Input type="number" value={form.target_weight} onChange={(e) => update('target_weight', e.target.value)} required />
                  <Select value={weightUnit} onChange={(e) => setWeightUnit(e.target.value)}>
                    <option value="kg">kg</option>
                    <option value="lb">lb</option>
                  </Select>
                </div>
              </Field>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <Field label="Activity level">
                <Select value={form.activity_level} onChange={(e) => update('activity_level', e.target.value)}>
                  <option value="sedentary">Sedentary</option>
                  <option value="light">Light</option>
                  <option value="moderate">Moderate</option>
                  <option value="active">Active</option>
                  <option value="very_active">Very active</option>
                </Select>
              </Field>
              <Field label="Wake time">
                <Input type="time" value={form.wake_time} onChange={(e) => update('wake_time', e.target.value)} required />
              </Field>
              <Field label="Sleep time">
                <Input type="time" value={form.sleep_time} onChange={(e) => update('sleep_time', e.target.value)} required />
              </Field>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <Field label="Diet preference">
                <Select value={form.diet_preference} onChange={(e) => update('diet_preference', e.target.value)}>
                  <option value="omnivore">Omnivore</option>
                  <option value="vegetarian">Vegetarian</option>
                  <option value="vegan">Vegan</option>
                  <option value="eggetarian">Eggetarian</option>
                  <option value="keto">Keto</option>
                </Select>
              </Field>
              <Field label="Intermittent fasting">
                <Select value={form.intermittent_fasting} onChange={(e) => update('intermittent_fasting', e.target.value)}>
                  <option value="none">None</option>
                  <option value="16_8">16:8</option>
                  <option value="18_6">18:6</option>
                  <option value="20_4">20:4</option>
                  <option value="omad">OMAD</option>
                </Select>
              </Field>
              <Field label="Weight loss phase">
                <Select value={form.weight_loss_phase} onChange={(e) => update('weight_loss_phase', e.target.value)}>
                  {phases.map((phase) => <option key={phase.value} value={phase.value}>{phase.label}</option>)}
                </Select>
              </Field>
            </div>

            <Field label="Allergies">
              <Input placeholder="peanuts, shellfish, lactose" value={form.allergies} onChange={(e) => update('allergies', e.target.value)} />
            </Field>

            <Button size="lg" disabled={submitting}>
              <CheckCircle2 className="h-5 w-5" />
              Generate plan
            </Button>
          </form>
        </Card>

        <motion.aside initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
          <StatCard label="Selected phase" value={preview.label} detail={preview.detail} tone="mint" />
          <Card>
            <h2 className="font-semibold text-ink">Safety note</h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              Express mode is intentionally aggressive. The app stores the plan and lets you adjust it later from Personal Details.
            </p>
          </Card>
        </motion.aside>
      </div>
    </main>
  )
}
