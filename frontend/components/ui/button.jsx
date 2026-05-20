import { cn } from '@/lib/utils'

export function Button({ className, variant = 'primary', size = 'md', ...props }) {
  const variants = {
    primary: 'bg-cobalt text-white hover:bg-blue-700',
    secondary: 'bg-white text-ink border border-line hover:bg-slate-50',
    danger: 'bg-coral text-white hover:bg-red-700',
    ghost: 'bg-transparent text-slate-700 hover:bg-slate-100'
  }
  const sizes = {
    sm: 'h-9 px-3 text-sm',
    md: 'h-10 px-4 text-sm',
    lg: 'h-12 px-5',
    icon: 'h-9 w-9 shrink-0 p-0 text-sm',
    iconSm: 'h-8 w-8 shrink-0 p-0 text-sm'
  }
  return (
    <button
      className={cn(
        'focus-ring inline-flex items-center justify-center gap-2 rounded-md font-semibold transition disabled:cursor-not-allowed disabled:opacity-60',
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    />
  )
}
