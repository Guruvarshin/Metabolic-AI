'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import { ChevronDown, Pencil, RefreshCcw, Save, Sparkles, Trash2, X } from 'lucide-react'
import toast from 'react-hot-toast'

import { Button } from '@/components/ui/button'
import { Card, StatCard } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { Field, Input, Select, Textarea } from '@/components/ui/field'
import { api } from '@/lib/api'
import { cn, formatNumber, groupByDate, nowTime, sum, todayIso } from '@/lib/utils'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

const meals = ['breakfast', 'lunch', 'snacks', 'dinner']
const units = ['grams', 'cups', 'ml', 'litres', 'tablespoons', 'teaspoons', 'pieces', 'serving']
const mealThemes = {
  breakfast: {
    dot: 'bg-cobalt',
    header: 'bg-blue-50/80',
    pill: 'border-blue-200 bg-white text-cobalt'
  },
  lunch: {
    dot: 'bg-mint',
    header: 'bg-emerald-50/80',
    pill: 'border-emerald-200 bg-white text-mint'
  },
  snacks: {
    dot: 'bg-saffron',
    header: 'bg-cyan-50/80',
    pill: 'border-cyan-200 bg-white text-saffron'
  },
  dinner: {
    dot: 'bg-cobalt',
    header: 'bg-sky-50/80',
    pill: 'border-sky-200 bg-white text-cobalt'
  }
}

const nutritionThemes = {
  calories: 'bg-blue-50 text-cobalt',
  protein: 'bg-blue-50 text-cobalt',
  carbs: 'bg-cyan-50 text-saffron',
  fat: 'bg-slate-100 text-slate-700',
  fiber: 'bg-emerald-50 text-mint'
}

export default function CalorieTracker({ profile }) {
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [parsing, setParsing] = useState(false)
  const [parsed, setParsed] = useState(null)
  const [natural, setNatural] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [openDates, setOpenDates] = useState({})
  const [form, setForm] = useState(defaultForm())
  const formCardRef = useRef(null)

  async function load() {
    setLoading(true)
    try {
      const data = await api.listFood(21)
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
      const result = await withToast(api.parseFood(natural), {
        loading: 'Parsing food and estimating nutrition...',
        success: 'Food parsed',
        error: 'Could not parse food'
      })
      setParsed(result)
      const extracted = result.extracted || {}
      setForm((current) => ({
        ...current,
        food_name: result.food_name || extracted.food_name || current.food_name,
        quantity: result.quantity || extracted.quantity || current.quantity,
        unit: result.unit || extracted.unit || current.unit,
        meal_type: result.meal_type || extracted.meal_type || current.meal_type,
        time_eaten: result.time_eaten || extracted.time_eaten || current.time_eaten,
        notes: extracted.notes || current.notes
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
        quantity: Number(form.quantity)
      }
      if (!editingId && parsed?.nutrition) payload.nutrition = parsed
      if (editingId) {
        await withToast(api.updateFood(editingId, payload), {
          loading: 'Updating food entry...',
          success: 'Food updated',
          error: 'Could not update food'
        })
      } else {
        await withToast(api.createFood(payload), {
          loading: 'Saving food entry...',
          success: 'Food saved',
          error: 'Could not save food'
        })
      }
      setForm(defaultForm())
      setParsed(null)
      setNatural('')
      setEditingId(null)
      setOpenDates((current) => ({ ...current, [payload.date]: true }))
      await load()
    } catch (error) {
      toast.error(getErrorMessage(error))
    }
  }

  function edit(entry) {
    setEditingId(entry.id)
    setParsed(null)
    setForm({
      date: entry.date,
      meal_type: entry.meal_type,
      food_name: entry.food_name,
      quantity: entry.quantity,
      unit: entry.unit,
      time_eaten: entry.time_eaten,
      notes: entry.notes || ''
    })
    setOpenDates((current) => ({ ...current, [entry.date]: true }))
    setTimeout(() => formCardRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 0)
  }

  function cancelEdit() {
    setEditingId(null)
    setParsed(null)
    setNatural('')
    setForm(defaultForm())
  }

  async function remove(id) {
    await withToast(api.deleteFood(id), {
      loading: 'Deleting food entry...',
      success: 'Food deleted',
      error: 'Could not delete food'
    })
    await load()
  }

  async function recalc(entry) {
    const result = await withToast(api.recalcFood({ entry_id: entry.id }), {
      loading: 'Recalculating nutrition...',
      success: 'Nutrition recalculated',
      error: 'Could not recalculate nutrition'
    })
    await load()
    toast(`Updated calories: ${formatNumber(result.calories || result.nutrition?.calories)} kcal`)
  }

  const grouped = useMemo(() => groupByDate(entries), [entries])
  const dates = Object.keys(grouped).sort((a, b) => b.localeCompare(a))
  const todayEntries = grouped[todayIso()] || []
  const target = profile.plan?.daily_calorie_target || 0
  const todayCalories = sum(todayEntries, 'calories')

  return (
    <div className="space-y-6">
      <div className="metric-grid">
        <StatCard label="Today consumed" value={`${formatNumber(todayCalories)} kcal`} detail={`Target ${formatNumber(target)} kcal`} tone={todayCalories <= target ? 'mint' : 'coral'} />
        <StatCard label="Protein" value={`${formatNumber(sum(todayEntries, 'protein_g'))} g`} detail={`Goal ${formatNumber(profile.plan?.protein_g)} g`} tone="cobalt" />
        <StatCard label="Fiber" value={`${formatNumber(sum(todayEntries, 'fiber_g'))} g`} detail={`Goal ${formatNumber(profile.plan?.fiber_g)} g`} tone="mint" />
        <StatCard label="Status" value={todayCalories <= target ? 'Green' : 'Red'} detail="Against daily target" tone={todayCalories <= target ? 'mint' : 'coral'} />
      </div>

      <Card ref={formCardRef}>
        {editingId ? (
          <div className="mb-4 flex flex-col gap-3 rounded-md border border-amber-200 bg-amber-50 p-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="font-semibold text-ink">Editing food entry</p>
              <p className="text-sm text-slate-600">Save to update this entry, or cancel to return to a new entry.</p>
            </div>
            <Button type="button" variant="secondary" size="sm" onClick={cancelEdit}>
              <X className="h-4 w-4" />
              Cancel
            </Button>
          </div>
        ) : null}
        <div className="grid gap-5 lg:grid-cols-[1fr_1.2fr]">
          <div>
            <Field
              label="AI food entry"
              description="Write it naturally. Example: 2 cups kambankool for breakfast at 8am."
            >
              <Textarea
                placeholder="2 cups kambankool for breakfast at 8am"
                value={natural}
                onChange={(e) => setNatural(e.target.value)}
              />
            </Field>
            <Button type="button" className="mt-3" variant="secondary" onClick={parseNatural} disabled={parsing}>
              <Sparkles className="h-4 w-4" />
              Parse with AI
            </Button>
          </div>

          <form className="grid gap-4" onSubmit={submit}>
            <div className="grid gap-3 md:grid-cols-3">
              <Field label="Date" description="The day this food should count toward.">
                <Input type="date" value={form.date} onChange={(e) => update('date', e.target.value)} required />
              </Field>
              <Field label="Meal" description="Choose where it fits in your day.">
                <Select value={form.meal_type} onChange={(e) => update('meal_type', e.target.value)}>
                  {meals.map((meal) => <option key={meal} value={meal}>{meal}</option>)}
                </Select>
              </Field>
              <Field label="Time" description="When you ate it. This helps daily patterns.">
                <Input type="time" value={form.time_eaten} onChange={(e) => update('time_eaten', e.target.value)} required />
              </Field>
            </div>
            <div className="grid gap-3 md:grid-cols-[1fr_120px_150px]">
              <Field label="Food" description="Dish or ingredient name. Local food names are okay.">
                <Input
                  placeholder="Kambankool, dosa, grilled chicken"
                  value={form.food_name}
                  onChange={(e) => update('food_name', e.target.value)}
                  required
                />
              </Field>
              <Field label="Quantity" description="Numbers only. Use the unit beside it.">
                <Input
                  type="number"
                  min="0.1"
                  step="0.1"
                  placeholder="2"
                  value={form.quantity}
                  onChange={(e) => update('quantity', e.target.value)}
                  required
                />
              </Field>
              <Field label="Unit" description="How the quantity should be measured.">
                <Select value={form.unit} onChange={(e) => update('unit', e.target.value)}>
                  {units.map((unit) => <option key={unit} value={unit}>{unit}</option>)}
                </Select>
              </Field>
            </div>
            <Field label="Notes" description="Optional recipe details like oil, chutney, curd, or portion notes.">
              <Input
                placeholder="With curd, less oil, homemade portion"
                value={form.notes}
                onChange={(e) => update('notes', e.target.value)}
              />
            </Field>
            <Button>
              <Save className="h-4 w-4" />
              {editingId ? 'Update food' : 'Save food'}
            </Button>
          </form>
        </div>
      </Card>

      {loading ? <p className="text-sm text-slate-500">Loading food entries</p> : null}
      {!loading && dates.length === 0 ? <EmptyState title="No food entries yet" body="Parsed or structured entries will appear here." /> : null}

      <div className="space-y-3">
        {dates.map((date) => {
          const dayEntries = grouped[date]
          const calories = sum(dayEntries, 'calories')
          const open = openDates[date]
          return (
            <Card key={date} className="p-0">
              <button
                className="focus-ring flex w-full items-center justify-between gap-3 p-4 text-left"
                onClick={() => setOpenDates((current) => ({ ...current, [date]: !open }))}
              >
                <div>
                  <p className="font-semibold text-ink">{date}</p>
                  <p className={cn('text-sm', calories <= target ? 'text-mint' : 'text-coral')}>
                    {formatNumber(calories)} kcal consumed
                  </p>
                </div>
                <ChevronDown className={cn('h-5 w-5 transition', open && 'rotate-180')} />
              </button>

              {open ? (
                <div className="border-t border-line bg-slate-50/40 p-4">
                  <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-4">
                    {meals.map((meal) => (
                      <MealColumn
                        key={meal}
                        meal={meal}
                        entries={dayEntries.filter((entry) => entry.meal_type === meal)}
                        onEdit={edit}
                        onDelete={remove}
                        onRecalc={recalc}
                      />
                    ))}
                  </div>
                </div>
              ) : null}
            </Card>
          )
        })}
      </div>
    </div>
  )
}

function MealColumn({ meal, entries, onEdit, onDelete, onRecalc }) {
  const theme = mealThemes[meal] || mealThemes.breakfast
  const mealCalories = sum(entries, 'calories')

  return (
    <section className="overflow-hidden rounded-lg border border-line bg-white shadow-sm">
      <div className={cn('border-b border-line px-4 py-3', theme.header)}>
        <div className="flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-2">
            <span className={cn('h-2.5 w-2.5 shrink-0 rounded-full', theme.dot)} />
            <h3 className="truncate text-sm font-bold capitalize text-ink">{meal}</h3>
          </div>
          <span className={cn('shrink-0 rounded-full border px-2.5 py-1 text-xs font-bold', theme.pill)}>
            {formatNumber(mealCalories)} kcal
          </span>
        </div>
        <p className="mt-1 text-xs text-slate-500">
          {entries.length} {entries.length === 1 ? 'item' : 'items'} logged
        </p>
      </div>

      <div className="space-y-3 p-3">
        {entries.length ? (
          entries.map((entry) => (
            <EntryRow key={entry.id} entry={entry} onEdit={onEdit} onDelete={onDelete} onRecalc={onRecalc} />
          ))
        ) : (
          <div className="rounded-md border border-dashed border-line bg-slate-50/70 px-3 py-6 text-center text-sm text-slate-500">
            No foods logged
          </div>
        )}
      </div>
    </section>
  )
}

function NutritionPill({ label, value, tone }) {
  return (
    <div className={cn('rounded-md px-2.5 py-2', nutritionThemes[tone])}>
      <span className="block text-[10px] font-bold uppercase opacity-70">{label}</span>
      <span className="mt-0.5 block text-sm font-bold">{value}</span>
    </div>
  )
}

function EntryRow({ entry, onEdit, onDelete, onRecalc }) {
  const source = textValue(entry.source || 'AI-calculated nutrition estimate')
  const model = textValue(entry.nutrition_model)
  const assumptions = textValue(entry.nutrition_assumptions || entry.calculation_basis)

  return (
    <div className="group rounded-lg border border-line bg-white p-3 shadow-sm transition hover:-translate-y-0.5 hover:shadow-soft">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-sm font-bold leading-5 text-ink">{entry.food_name}</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            <span className="rounded-full bg-slate-100 px-2 py-1 text-xs font-medium text-slate-600">
              {entry.quantity} {entry.unit}
            </span>
            <span className="rounded-full bg-slate-100 px-2 py-1 text-xs font-medium text-slate-600">
              {entry.time_eaten}
            </span>
          </div>
        </div>
        <div className="flex shrink-0 gap-1.5">
          <Button
            type="button"
            size="iconSm"
            variant="secondary"
            title="Edit food entry"
            aria-label={`Edit ${entry.food_name}`}
            onClick={() => onEdit(entry)}
          >
            <Pencil className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            size="iconSm"
            variant="secondary"
            title="Recalculate nutrition"
            aria-label={`Recalculate nutrition for ${entry.food_name}`}
            onClick={() => onRecalc(entry)}
          >
            <RefreshCcw className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            size="iconSm"
            variant="ghost"
            className="text-coral hover:bg-red-50"
            title="Delete food entry"
            aria-label={`Delete ${entry.food_name}`}
            onClick={() => onDelete(entry.id)}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </div>
      <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
        <NutritionPill label="Calories" value={`${formatNumber(entry.calories)} kcal`} tone="calories" />
        <NutritionPill label="Protein" value={`${formatNumber(entry.protein_g)} g`} tone="protein" />
        <NutritionPill label="Carbs" value={`${formatNumber(entry.carbs_g)} g`} tone="carbs" />
        <NutritionPill label="Fat" value={`${formatNumber(entry.fat_g)} g`} tone="fat" />
        <NutritionPill label="Fiber" value={`${formatNumber(entry.fiber_g)} g`} tone="fiber" />
      </div>
      <div className="mt-3 rounded-md border border-blue-100 bg-blue-50/70 px-3 py-2 text-xs text-slate-600">
        <span className="font-bold text-cobalt">{source}</span>
        {model ? <span className="ml-1 text-slate-500">({model})</span> : null}
        {assumptions ? <span className="mt-1 block leading-5">{assumptions}</span> : null}
      </div>
    </div>
  )
}

function defaultForm() {
  return {
    date: todayIso(),
    meal_type: 'breakfast',
    food_name: '',
    quantity: '',
    unit: 'grams',
    time_eaten: nowTime(),
    notes: ''
  }
}

function textValue(value) {
  if (!value) return ''
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.map(textValue).filter(Boolean).join(', ')
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}
