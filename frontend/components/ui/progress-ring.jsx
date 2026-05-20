export function ProgressRing({ value, label, sublabel }) {
  const clamped = Math.max(0, Math.min(100, value || 0))
  const bg = `conic-gradient(#0fae8a ${clamped}%, #d7e9f3 0)`
  return (
    <div className="flex items-center gap-4">
      <div className="grid h-24 w-24 place-items-center rounded-full" style={{ background: bg }}>
        <div className="grid h-20 w-20 place-items-center rounded-full bg-white text-lg font-bold text-ink">
          {Math.round(clamped)}%
        </div>
      </div>
      <div>
        <p className="font-semibold text-ink">{label}</p>
        <p className="text-sm text-slate-500">{sublabel}</p>
      </div>
    </div>
  )
}
