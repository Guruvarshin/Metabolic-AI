'use client'

import { useEffect, useMemo, useState } from 'react'
import { ChevronDown, Dumbbell, Pencil, RefreshCcw, Save, Sparkles, Trash2 } from 'lucide-react'
import toast from 'react-hot-toast'

import { Button } from '@/components/ui/button'
import { Card, StatCard } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { Field, Input, Select, Textarea } from '@/components/ui/field'
import { api } from '@/lib/api'
import { cn, formatNumber, groupByDate, nowTime, sum, todayIso } from '@/lib/utils'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

export default function BurnTracker({ profile }) {
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [natural, setNatural] = useState('')
  const [parsing, setParsing] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [openDates, setOpenDates] = useState({})
  const [form, setForm] = useState(defaultForm())

  async function load() {
    setLoading(true)
    try {
      const data = await api.listExercise(21)
      setEntries(data)
      const firstDate = data[0]?.date || todayIso()
      setOpenDates((current) => Object.keys(current).length ? current : { [firstDate]: true })
    } catch (error) {
      toast.error(getErrorMessage(error))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  function update(key, value) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  async function parseNatural() {
    if (!natural.trim()) return
    setParsing(true)
    try {
      const result = await withToast(api.parseExercise(natural), {
        loading: 'Parsing activity...',
        success: 'Activity parsed',
        error: 'Could not parse activity'
      })
      setForm((current) => ({
        ...current,
        exercise_name: result.exercise_name || current.exercise_name,
        duration_minutes: result.duration_minutes || current.duration_minutes,
        steps: result.steps || '',
        sets: result.sets || '',
        reps: result.reps || '',
        intensity: result.intensity || current.intensity,
        met_value: result.met_value
      }))
      if (result.needs_clarification) toast('Parsed with low confidence')
    } catch (error) {
      toast.error(getErrorMessage(error))
    } finally {
      setParsing(false)
    }
  }

  async function submit(event) {
    event.preventDefault()
    try {
      const payload = {
        ...form,
        sets: form.sets ? Number(form.sets) : null,
        reps: form.reps ? Number(form.reps) : null,
        steps: form.steps ? Number(form.steps) : null,
        duration_minutes: form.duration_minutes ? Number(form.duration_minutes) : null,
        met_value: form.met_value ? Number(form.met_value) : null
      }
      if (editingId) {
        await withToast(api.updateExercise(editingId, payload), {
          loading: 'Updating activity...',
          success: 'Activity updated',
          error: 'Could not update activity'
        })
      } else {
        await withToast(api.createExercise(payload), {
          loading: 'Saving activity...',
          success: 'Activity saved',
          error: 'Could not save activity'
        })
      }
      setForm(defaultForm())
      setEditingId(null)
      setNatural('')
      await load()
    } catch (error) {
      toast.error(getErrorMessage(error))
    }
  }

  function edit(entry) {
    setEditingId(entry.id)
    setForm({
      date: entry.date,
      exercise_name: entry.exercise_name,
      sets: entry.sets || '',
      reps: entry.reps || '',
      duration_minutes: entry.duration_minutes || '',
      steps: entry.steps || '',
      intensity: entry.intensity || 'moderate',
      time_logged: entry.time_logged,
      notes: entry.notes || '',
      met_value: entry.met_value || ''
    })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function remove(id) {
    await withToast(api.deleteExercise(id), {
      loading: 'Deleting activity...',
      success: 'Activity deleted',
      error: 'Could not delete activity'
    })
    await load()
  }

  async function recalc(entry) {
    const result = await withToast(api.recalcExercise({ entry_id: entry.id }), {
      loading: 'Recalculating burn...',
      success: 'Burn recalculated',
      error: 'Could not recalculate burn'
    })
    await load()
    toast(`Updated burn: ${formatNumber(result.calories_burned)} kcal`)
  }

  const grouped = useMemo(() => groupByDate(entries), [entries])
  const dates = Object.keys(grouped).sort((a, b) => b.localeCompare(a))
  const todayEntries = grouped[todayIso()] || []
  const goal = profile.plan?.daily_burn_goal_calories || 0
  const todayBurn = sum(todayEntries, 'calories_burned')

  return (
    <div className="space-y-6">
      <div className="metric-grid">
        <StatCard label="Today burned" value={`${formatNumber(todayBurn)} kcal`} detail={`Goal ${formatNumber(goal)} kcal`} tone={todayBurn >= goal ? 'mint' : 'cobalt'} icon={Dumbbell} />
        <StatCard label="Logged sessions" value={todayEntries.length} detail="Today" tone="cobalt" />
        <StatCard label="Status" value={todayBurn >= goal ? 'Green' : 'Red'} detail="Against burn goal" tone={todayBurn >= goal ? 'mint' : 'coral'} />
        <StatCard label="Net support" value={`${formatNumber(todayBurn * 0.3)} kcal`} detail="Estimated deficit assist" tone="mint" />
      </div>

      <Card>
        <div className="grid gap-5 lg:grid-cols-[1fr_1.2fr]">
          <div>
            <Field
              label="AI activity entry"
              description="Write it naturally. Example: 10000 steps, or 4 sets of 12 squats for 35 minutes."
            >
              <Textarea
                placeholder="10000 steps, or 4 sets of 12 squats for 35 minutes"
                value={natural}
                onChange={(e) => setNatural(e.target.value)}
              />
            </Field>
            <Button type="button" variant="secondary" className="mt-3" onClick={parseNatural} disabled={parsing}>
              <Sparkles className="h-4 w-4" />
              Parse with AI
            </Button>
          </div>

          <form className="grid gap-4" onSubmit={submit}>
            <div className="grid gap-3 md:grid-cols-3">
              <Field label="Date" description="The day this activity should count toward.">
                <Input type="date" value={form.date} onChange={(e) => update('date', e.target.value)} required />
              </Field>
              <Field label="Time" description="When you did the workout or activity.">
                <Input type="time" value={form.time_logged} onChange={(e) => update('time_logged', e.target.value)} required />
              </Field>
              <Field label="Intensity" description="Used to pick the closest MET value.">
                <Select value={form.intensity} onChange={(e) => update('intensity', e.target.value)}>
                  <option value="light">Light</option>
                  <option value="moderate">Moderate</option>
                  <option value="intense">Intense</option>
                </Select>
              </Field>
            </div>
            <Field label="Exercise" description="Activity name, workout, sport, or movement.">
              <Input
                placeholder="Walking, cycling, squats, jump rope"
                value={form.exercise_name}
                onChange={(e) => update('exercise_name', e.target.value)}
                required
              />
            </Field>
            <div className="grid gap-3 md:grid-cols-4">
              <Field label="Sets" description="Optional strength-training sets.">
                <Input type="number" min="1" placeholder="4" value={form.sets} onChange={(e) => update('sets', e.target.value)} />
              </Field>
              <Field label="Reps" description="Optional reps per set.">
                <Input type="number" min="1" placeholder="12" value={form.reps} onChange={(e) => update('reps', e.target.value)} />
              </Field>
              <Field label="Duration" description="Minutes spent exercising.">
                <Input type="number" min="1" placeholder="35" value={form.duration_minutes} onChange={(e) => update('duration_minutes', e.target.value)} />
              </Field>
              <Field label="Steps" description="Use for walking or running step logs.">
                <Input type="number" min="1" placeholder="10000" value={form.steps} onChange={(e) => update('steps', e.target.value)} />
              </Field>
            </div>
            <Field label="Notes" description="Optional pace, equipment, route, or effort details.">
              <Input
                placeholder="Brisk pace, treadmill incline, outdoor cycling"
                value={form.notes}
                onChange={(e) => update('notes', e.target.value)}
              />
            </Field>
            <Button>
              <Save className="h-4 w-4" />
              {editingId ? 'Save edit' : 'Save activity'}
            </Button>
          </form>
        </div>
      </Card>

      {loading ? <p className="text-sm text-slate-500">Loading activity entries</p> : null}
      {!loading && dates.length === 0 ? <EmptyState title="No burn entries yet" body="Structured workouts and parsed activities will appear here." /> : null}

      <div className="space-y-3">
        {dates.map((date) => {
          const dayEntries = grouped[date]
          const burned = sum(dayEntries, 'calories_burned')
          const open = openDates[date]
          return (
            <Card key={date} className="p-0">
              <button
                className="focus-ring flex w-full items-center justify-between gap-3 p-4 text-left"
                onClick={() => setOpenDates((current) => ({ ...current, [date]: !open }))}
              >
                <div>
                  <p className="font-semibold text-ink">{date}</p>
                  <p className={cn('text-sm', burned >= goal ? 'text-mint' : 'text-coral')}>{formatNumber(burned)} kcal burned</p>
                </div>
                <ChevronDown className={cn('h-5 w-5 transition', open && 'rotate-180')} />
              </button>
              {open ? (
                <div className="grid gap-3 border-t border-line p-4 md:grid-cols-2 xl:grid-cols-3">
                  {dayEntries.map((entry) => (
                    <ActivityRow key={entry.id} entry={entry} onEdit={edit} onDelete={remove} onRecalc={recalc} />
                  ))}
                </div>
              ) : null}
            </Card>
          )
        })}
      </div>
    </div>
  )
}

function ActivityRow({ entry, onEdit, onDelete, onRecalc }) {
  const source = textValue(entry.source)
  const model = textValue(entry.burn_model)
  const assumptions = textValue(entry.burn_assumptions || entry.calculation_basis)

  return (
    <div className="rounded-lg border border-line bg-slate-50 p-3">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="break-words font-semibold text-ink">{entry.exercise_name}</p>
          <p className="text-xs text-slate-500">{entry.duration_minutes} min - {entry.intensity} - {entry.time_logged}</p>
          <p className="mt-1 text-sm text-slate-700">{formatNumber(entry.calories_burned)} kcal - MET {formatNumber(entry.met_value, 1)}</p>
          {source ? (
            <div className="mt-2 rounded-md border border-emerald-100 bg-emerald-50/70 px-2.5 py-2 text-xs text-slate-600">
              <span className="font-bold text-mint">{source}</span>
              {model ? <span className="ml-1 text-slate-500">({model})</span> : null}
              {assumptions ? <span className="mt-1 block leading-5">{assumptions}</span> : null}
            </div>
          ) : null}
        </div>
        <div className="flex shrink-0 gap-1.5">
          <Button
            type="button"
            size="icon"
            variant="secondary"
            title="Edit activity"
            aria-label={`Edit ${entry.exercise_name}`}
            onClick={() => onEdit(entry)}
          >
            <Pencil className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            size="icon"
            variant="secondary"
            title="Recalculate burn"
            aria-label={`Recalculate burn for ${entry.exercise_name}`}
            onClick={() => onRecalc(entry)}
          >
            <RefreshCcw className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            size="icon"
            variant="ghost"
            className="text-coral hover:bg-red-50"
            title="Delete activity"
            aria-label={`Delete ${entry.exercise_name}`}
            onClick={() => onDelete(entry.id)}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  )
}

function textValue(value) {
  if (!value) return ''
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.map(textValue).filter(Boolean).join(', ')
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

function defaultForm() {
  return {
    date: todayIso(),
    exercise_name: '',
    sets: '',
    reps: '',
    duration_minutes: '',
    steps: '',
    intensity: 'moderate',
    time_logged: nowTime(),
    notes: '',
    met_value: ''
  }
}
