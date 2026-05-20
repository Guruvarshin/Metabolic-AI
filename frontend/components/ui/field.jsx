import { cn } from '@/lib/utils'

export function Field({ label, description, children, className }) {
  return (
    <label className={cn('block', className)}>
      <span className="mb-1.5 block text-sm font-semibold text-slate-700">{label}</span>
      {children}
      {description ? (
        <span className="mt-1.5 block text-xs leading-5 text-slate-500">{description}</span>
      ) : null}
    </label>
  )
}

export function Input(props) {
  return (
    <input
      className="focus-ring h-10 w-full rounded-md border border-line bg-white px-3 text-sm text-ink placeholder:text-slate-400"
      {...props}
    />
  )
}

export function Select({ children, ...props }) {
  return (
    <select
      className="focus-ring h-10 w-full rounded-md border border-line bg-white px-3 text-sm text-ink"
      {...props}
    >
      {children}
    </select>
  )
}

export function Textarea(props) {
  return (
    <textarea
      className="focus-ring min-h-24 w-full rounded-md border border-line bg-white px-3 py-2 text-sm text-ink placeholder:text-slate-400"
      {...props}
    />
  )
}
