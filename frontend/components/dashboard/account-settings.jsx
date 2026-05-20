'use client'

import { useState } from 'react'
import { LogOut, ShieldAlert, Trash2 } from 'lucide-react'
import toast from 'react-hot-toast'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Field, Input } from '@/components/ui/field'
import { api } from '@/lib/api'
import { useAuth } from '@/lib/auth-context'
import { getErrorMessage, withToast } from '@/lib/toast-utils'

export default function AccountSettings({ profile, onSignOut }) {
  const { logout } = useAuth()
  const [confirmText, setConfirmText] = useState('')
  const [deleting, setDeleting] = useState(false)

  async function deleteAccount() {
    if (confirmText.trim() !== 'DELETE') {
      toast.error('Type DELETE to confirm account deletion')
      return
    }
    if (!confirm('This permanently deletes your Firebase account, email identity, profile, food logs, activity logs, weights, rewards, and AI traces. Continue?')) {
      return
    }

    setDeleting(true)
    try {
      await withToast(api.deleteAccount(), {
        loading: 'Deleting account and all tracking data...',
        success: 'Account deleted',
        error: 'Could not delete account'
      })
      await logout()
      window.location.replace('/login')
    } catch (error) {
      setDeleting(false)
      toast.error(getErrorMessage(error))
    }
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-cobalt">
              <ShieldAlert className="h-4 w-4" />
              Account
            </div>
            <h2 className="mt-2 text-2xl font-bold text-ink">{profile.email || profile.profile?.name || 'Signed-in user'}</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
              Sign out keeps all of your data. Delete account permanently removes your login identity and every app record linked to it.
            </p>
          </div>
          <Button type="button" variant="secondary" onClick={onSignOut}>
            <LogOut className="h-4 w-4" />
            Sign out
          </Button>
        </div>
      </Card>

      <Card className="border-coral/30 bg-red-50/40">
        <div className="grid gap-5 lg:grid-cols-[1fr_320px] lg:items-end">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-coral">
              <Trash2 className="h-4 w-4" />
              Danger zone
            </div>
            <h2 className="mt-2 text-2xl font-bold text-ink">Delete account</h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              This deletes your Firebase account, email identity, profile, food entries, exercise entries, weight logs, summaries, rewards, and AI run history.
            </p>
          </div>
          <div className="grid gap-3">
            <Field label="Type DELETE" description="Required before permanent deletion.">
              <Input value={confirmText} onChange={(event) => setConfirmText(event.target.value)} placeholder="DELETE" />
            </Field>
            <Button type="button" variant="danger" onClick={deleteAccount} disabled={deleting || confirmText.trim() !== 'DELETE'}>
              <Trash2 className="h-4 w-4" />
              {deleting ? 'Deleting account' : 'Delete account'}
            </Button>
          </div>
        </div>
      </Card>
    </div>
  )
}
