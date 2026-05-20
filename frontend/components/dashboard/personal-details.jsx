'use client'

import { useState } from 'react'
import { Save, Trash2 } from 'lucide-react'
import toast from 'react-hot-toast'

import { Button } from '@/components/ui/button'
import { Card, StatCard } from '@/components/ui/card'
import { Field, Input, Select } from '@/components/ui/field'
import { api } from '@/lib/api'
import { formatNumber } from '@/lib/utils'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

export default function PersonalDetails({ profile, onProfileChange }) {
  const [form, setForm] = useState(profile.profile)
  const [saving, setSaving] = useState(false)

  function update(key, value) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  async function save(event) {
    event.preventDefault()
    setSaving(true)
    try {
      await withToast(api.updateProfile({
        ...form,
        age: Number(form.age),
        height_cm: Number(form.height_cm),
        weight_kg: Number(form.weight_kg),
        target_weight_kg: Number(form.target_weight_kg)
      }), {
        loading: 'Saving profile and recalculating plan...',
        success: 'Profile saved',
        error: 'Could not save profile'
      })
      await onProfileChange()
    } catch (error) {
      toast.error(getErrorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  async function removeProfile() {
    if (!confirm('Delete your app profile and tracking data? Firebase login remains until you delete it from Firebase.')) return
    try {
      await withToast(api.deleteProfile(), {
        loading: 'Deleting profile data...',
        success: 'Profile deleted',
        error: 'Could not delete profile'
      })
      window.location.href = '/onboarding'
    } catch (error) {
      toast.error(getErrorMessage(error))
    }
  }

  const plan = profile.plan || {}

  return (
    <div className="space-y-6">
      <div className="metric-grid">
        <StatCard label="Daily target" value={`${formatNumber(plan.daily_calorie_target)} kcal`} detail="Food intake" tone="mint" />
        <StatCard label="Burn goal" value={`${formatNumber(plan.daily_burn_goal_calories)} kcal`} detail="Daily activity" tone="cobalt" />
        <StatCard label="Protein" value={`${formatNumber(plan.protein_g)} g`} detail="Daily target" tone="cobalt" />
        <StatCard label="Goal timeline" value={`${plan.estimated_days_to_goal || 0} days`} detail={plan.estimated_goal_date} tone="mint" />
      </div>

      <Card>
        <form className="grid gap-5" onSubmit={save}>
          <div className="grid gap-4 md:grid-cols-3">
            <Field label="Name">
              <Input value={form.name || ''} onChange={(e) => update('name', e.target.value)} required />
            </Field>
            <Field label="Age">
              <Input type="number" value={form.age || ''} onChange={(e) => update('age', e.target.value)} required />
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
            <Field label="Height (cm)">
              <Input type="number" value={form.height_cm || ''} onChange={(e) => update('height_cm', e.target.value)} required />
            </Field>
            <Field label="Current weight (kg)">
              <Input type="number" value={form.weight_kg || ''} onChange={(e) => update('weight_kg', e.target.value)} required />
            </Field>
            <Field label="Target weight (kg)">
              <Input type="number" value={form.target_weight_kg || ''} onChange={(e) => update('target_weight_kg', e.target.value)} required />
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
              <Input type="time" value={form.wake_time || ''} onChange={(e) => update('wake_time', e.target.value)} required />
            </Field>
            <Field label="Sleep time">
              <Input type="time" value={form.sleep_time || ''} onChange={(e) => update('sleep_time', e.target.value)} required />
            </Field>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <Field label="Diet preference">
              <Input value={form.diet_preference || ''} onChange={(e) => update('diet_preference', e.target.value)} />
            </Field>
            <Field label="Intermittent fasting">
              <Select value={form.intermittent_fasting || 'none'} onChange={(e) => update('intermittent_fasting', e.target.value)}>
                <option value="none">None</option>
                <option value="16_8">16:8</option>
                <option value="18_6">18:6</option>
                <option value="20_4">20:4</option>
                <option value="omad">OMAD</option>
              </Select>
            </Field>
            <Field label="Weight loss phase">
              <Select value={form.weight_loss_phase} onChange={(e) => update('weight_loss_phase', e.target.value)}>
                <option value="healthy">Healthy</option>
                <option value="fast">Fast</option>
                <option value="express">Express</option>
              </Select>
            </Field>
          </div>

          <Field label="Allergies">
            <Input
              value={(form.allergies || []).join(', ')}
              onChange={(e) => update('allergies', e.target.value.split(',').map((item) => item.trim()).filter(Boolean))}
            />
          </Field>

          <div className="flex flex-col gap-3 sm:flex-row sm:justify-between">
            <Button disabled={saving}>
              <Save className="h-4 w-4" />
              Save profile
            </Button>
            <Button type="button" variant="danger" onClick={removeProfile}>
              <Trash2 className="h-4 w-4" />
              Delete profile
            </Button>
          </div>
        </form>
      </Card>
    </div>
  )
}
