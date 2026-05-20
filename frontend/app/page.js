'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { AppLogo } from '@/components/ui/app-logo'
import { useAuth } from '@/lib/auth-context'

export default function HomePage() {
  const router = useRouter()
  const { user, loading } = useAuth()

  useEffect(() => {
    if (!loading) router.replace(user ? '/dashboard' : '/login')
  }, [loading, user, router])

  return (
    <main className="flex min-h-screen items-center justify-center">
      <AppLogo />
    </main>
  )
}
