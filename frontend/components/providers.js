'use client'

import { Toaster } from 'react-hot-toast'
import { AuthProvider } from '@/lib/auth-context'

export default function Providers({ children }) {
  return (
    <AuthProvider>
      {children}
      <Toaster position="top-right" toastOptions={{ duration: 3500 }} />
    </AuthProvider>
  )
}

