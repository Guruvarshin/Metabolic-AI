'use client'

import { useEffect, useMemo, useState } from 'react'
import { Award, Flame, Scale, Target } from 'lucide-react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from 'recharts'
import toast from 'react-hot-toast'

import { Button } from '@/components/ui/button'
import { Card, StatCard } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { Field, Input } from '@/components/ui/field'
import { ProgressRing } from '@/components/ui/progress-ring'
import { api } from '@/lib/api'
import { formatNumber, todayIso } from '@/lib/utils'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

export default function StatsDashboard({ profile, onProfileChange }) {
  const [history, setHistory] = useState(null)
  const [weight, setWeight] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    try {
      const data = await api.getHistory(60)
      setHistory(data)
    } catch (error) {
      toast.error(getErrorMessage(error))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function logWeight(event) {
    event.preventDefault()
    try {
      await withToast(api.logWeight({ date: todayIso(), weight_kg: Number(weight) }), {
        loading: 'Logging weight and checking milestones...',
        success: 'Weight logged',
        error: 'Could not log weight'
      })
      setWeight('')
      await load()
      await onProfileChange()
    } catch (error) {
      toast.error(getErrorMessage(error))
    }
  }

  const summaries = history?.summaries || []
  const weights = history?.weights || []
  const rewards = history?.rewards || []
  const latestWeight = weights[weights.length - 1]?.weight_kg || profile.profile.weight_kg
  const startWeight = profile.profile.start_weight_kg || profile.profile.weight_kg
  const targetWeight = profile.profile.target_weight_kg
  const progress = startWeight === targetWeight
    ? 100
    : ((startWeight - latestWeight) / (startWeight - targetWeight)) * 100

  const totals = useMemo(() => ({
    deficit: summaries.reduce((total, item) => total + Number(item.net_deficit || 0), 0),
    burn: summaries.reduce((total, item) => total + Number(item.calories_burned || 0), 0),
    intake: summaries.reduce((total, item) => total + Number(item.calories_consumed || 0), 0)
  }), [summaries])

  if (loading) return <p className="text-sm text-slate-500">Loading analytics</p>

  return (
    <div className="space-y-6">
      <div className="metric-grid">
        <StatCard label="Estimated deficit" value={`${formatNumber(totals.deficit)} kcal`} detail="Tracked period" tone="mint" icon={Target} />
        <StatCard label="Burn history" value={`${formatNumber(totals.burn)} kcal`} detail="Tracked period" tone="cobalt" icon={Flame} />
        <StatCard label="Reward points" value={profile.reward_points || 0} detail={`${rewards.length} milestones`} tone="mint" icon={Award} />
        <StatCard label="Latest weight" value={`${formatNumber(latestWeight, 1)} kg`} detail={`Target ${formatNumber(targetWeight, 1)} kg`} tone="cobalt" icon={Scale} />
      </div>

      <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
        <Card>
          <ProgressRing value={progress} label="Verified weight progress" sublabel={`${formatNumber(startWeight - latestWeight, 1)} kg logged loss`} />
          <form className="mt-6 flex gap-3" onSubmit={logWeight}>
            <Field label="Log weight" className="flex-1">
              <Input type="number" step="0.1" value={weight} onChange={(e) => setWeight(e.target.value)} required />
            </Field>
            <Button className="mt-6">Save</Button>
          </form>
        </Card>

        <Card>
          <h2 className="mb-4 font-semibold text-ink">Net deficit trend</h2>
          {summaries.length ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={summaries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#d7e9f3" />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="net_deficit" stroke="#0fae8a" fill="#0fae8a" fillOpacity={0.16} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : <EmptyState title="No deficit history" body="Daily summaries appear after food or activity entries." />}
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <h2 className="mb-4 font-semibold text-ink">Intake vs burn</h2>
          {summaries.length ? (
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summaries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#d7e9f3" />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="calories_consumed" name="Consumed" fill="#1d6fea" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="calories_burned" name="Burned" fill="#0fae8a" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <EmptyState title="No calorie history" body="Save entries to populate this chart." />}
        </Card>

        <Card>
          <h2 className="mb-4 font-semibold text-ink">Weight tracking</h2>
          {weights.length ? (
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={weights}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#d7e9f3" />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} domain={['dataMin - 2', 'dataMax + 2']} />
                  <Tooltip />
                  <Line type="monotone" dataKey="weight_kg" name="Weight" stroke="#1d6fea" strokeWidth={2} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : <EmptyState title="No weight logs" body="Log a weight entry to start verified progress tracking." />}
        </Card>
      </div>

      <Card>
        <h2 className="mb-4 font-semibold text-ink">Milestones</h2>
        {rewards.length ? (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {rewards.map((reward) => (
              <div key={reward.id || reward.reward_key} className="rounded-lg border border-line bg-amber-50 p-4">
                <p className="font-semibold text-ink">🏆 {reward.title}</p>
                <p className="mt-1 text-sm text-slate-600">{reward.description}</p>
                <p className="mt-2 text-sm font-semibold text-mint">+{reward.points} points</p>
              </div>
            ))}
          </div>
        ) : <EmptyState title="No milestones yet" body="Verified weight milestones will appear here." />}
      </Card>
    </div>
  )
}
