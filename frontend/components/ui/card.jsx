import { forwardRef } from 'react'

import { cn } from '@/lib/utils'

export const Card = forwardRef(function Card({ className, ...props }, ref) {
  return <section ref={ref} className={cn('panel p-5', className)} {...props} />
})

export function StatCard({ label, value, detail, tone = 'cobalt', icon: Icon }) {
  const tones = {
    cobalt: 'text-cobalt bg-blue-50',
    mint: 'text-mint bg-emerald-50',
    coral: 'text-coral bg-red-50',
    saffron: 'text-saffron bg-cyan-50'
  }
  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-500">{label}</p>
          <p className="mt-2 text-2xl font-bold text-ink">{value}</p>
          {detail ? <p className="mt-1 text-sm text-slate-500">{detail}</p> : null}
        </div>
        {Icon ? (
          <span className={cn('rounded-md p-2', tones[tone])}>
            <Icon className="h-5 w-5" />
          </span>
        ) : null}
      </div>
    </Card>
  )
}
