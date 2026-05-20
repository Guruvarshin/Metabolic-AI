'use client'

import { useEffect, useMemo, useState } from 'react'
import { useRouter } from 'next/navigation'
import { motion } from 'framer-motion'
import { BarChart3, Flame, LogOut, ShieldAlert, UserRound, Utensils } from 'lucide-react'
import toast from 'react-hot-toast'

import AccountSettings from '@/components/dashboard/account-settings'
import BurnTracker from '@/components/dashboard/burn-tracker'
import CalorieTracker from '@/components/dashboard/calorie-tracker'
import PersonalDetails from '@/components/dashboard/personal-details'
import StatsDashboard from '@/components/dashboard/stats-dashboard'
import ProtectedRoute from '@/components/protected-route'
import { AppLogo } from '@/components/ui/app-logo'
import { Button } from '@/components/ui/button'
import { api } from '@/lib/api'
import { useAuth } from '@/lib/auth-context'
import { cn } from '@/lib/utils'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

const tabs = [
  { id: 'details', label: 'Personal Details', icon: UserRound },
  { id: 'calories', label: 'Calorie Tracker', icon: Utensils },
  { id: 'burn', label: 'Burn Tracker', icon: Flame },
  { id: 'stats', label: 'Stats', icon: BarChart3 },
  { id: 'account', label: 'Account', icon: ShieldAlert }
]

export default function DashboardPage() {
  return (
    <ProtectedRoute>
      <Dashboard />
    </ProtectedRoute>
  )
}

function Dashboard() {
  const router = useRouter()
  const { logout } = useAuth()
  const [active, setActive] = useState('calories')
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [signingOut, setSigningOut] = useState(false)

  async function loadProfile() {
    setLoading(true)
    try {
      const data = await withToast(api.getProfile(), {
        loading: 'Loading dashboard...',
        success: 'Dashboard loaded',
        error: 'Could not load dashboard'
      })
      setProfile(data)
    } catch (error) {
      if (error.response?.status === 404) router.replace('/onboarding')
      else toast.error(getErrorMessage(error))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadProfile()
  }, [])

  const activeTab = useMemo(() => tabs.find((tab) => tab.id === active), [active])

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

  if (loading || !profile) {
    return <main className="flex min-h-screen items-center justify-center text-sm text-slate-600">Loading dashboard</main>
  }

  return (
    <main className="min-h-screen">
      <header className="border-b border-line bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-5 md:flex-row md:items-center md:justify-between">
          <div>
            <AppLogo markClassName="h-11 w-11" />
            <h1 className="mt-1 text-3xl font-bold text-ink">Hi, {profile.profile.name}</h1>
          </div>
          <Button type="button" variant="secondary" onClick={handleSignOut} disabled={signingOut}>
            <LogOut className="h-4 w-4" />
            {signingOut ? 'Signing out' : 'Sign out'}
          </Button>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-4 py-6">
        <nav className="grid gap-2 rounded-lg border border-line bg-white p-2 shadow-soft sm:grid-cols-2 lg:grid-cols-5">
          {tabs.map((tab) => {
            const Icon = tab.icon
            return (
              <button
                key={tab.id}
                onClick={() => {
                  if (tab.id !== active) toast.loading(`Loading ${tab.label}...`, { id: 'tab-loading', duration: 700 })
                  setActive(tab.id)
                }}
                className={cn(
                  'focus-ring flex h-11 items-center justify-center gap-2 rounded-md text-sm font-semibold transition',
                  active === tab.id ? 'bg-ink text-white' : 'text-slate-600 hover:bg-slate-100'
                )}
              >
                <Icon className="h-4 w-4" />
                {tab.label}
              </button>
            )
          })}
        </nav>

        <motion.section
          key={activeTab.id}
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2 }}
          className="mt-6"
        >
          {active === 'details' ? <PersonalDetails profile={profile} onProfileChange={loadProfile} /> : null}
          {active === 'calories' ? <CalorieTracker profile={profile} /> : null}
          {active === 'burn' ? <BurnTracker profile={profile} /> : null}
          {active === 'stats' ? <StatsDashboard profile={profile} onProfileChange={loadProfile} /> : null}
          {active === 'account' ? <AccountSettings profile={profile} onSignOut={handleSignOut} /> : null}
        </motion.section>
      </div>
    </main>
  )
}
