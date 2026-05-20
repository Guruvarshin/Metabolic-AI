import './globals.css'
import Providers from '@/components/providers'

export const metadata = {
  title: 'Metabolic AI',
  description: 'AI-powered calorie tracking with verified nutrition data.',
  icons: {
    icon: '/logo/icon-64.png',
    shortcut: '/logo/icon-64.png',
    apple: '/logo/logo-512.png'
  }
}

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body suppressHydrationWarning>
        <Providers>{children}</Providers>
      </body>
    </html>
  )
}
