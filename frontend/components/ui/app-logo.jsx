import { cn } from '@/lib/utils'

export function AppLogo({ className, markClassName, textClassName, showText = true }) {
  return (
    <div className={cn('flex items-center gap-3', className)}>
      <img
        src="/logo/logo-512.png"
        alt="Metabolic AI logo"
        className={cn('h-10 w-10 rounded-md object-cover ring-1 ring-line', markClassName)}
      />
      {showText ? (
        <div className={cn('leading-tight', textClassName)}>
          <p className="text-sm font-semibold uppercase tracking-wide text-mint">Metabolic AI</p>
          <p className="text-xs font-medium text-slate-500">Agentic calorie tracker</p>
        </div>
      ) : null}
    </div>
  )
}
