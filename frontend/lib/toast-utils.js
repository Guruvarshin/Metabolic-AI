import toast from 'react-hot-toast'

export function getErrorMessage(error, fallback = 'Something went wrong') {
  const detail = error?.response?.data?.detail

  if (typeof detail === 'string') return detail

  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === 'string') return item
        if (item && typeof item === 'object') {
          const location = Array.isArray(item.loc) ? item.loc.filter(Boolean).join('.') : ''
          return location ? `${location}: ${item.msg || 'Invalid value'}` : item.msg || 'Invalid value'
        }
        return String(item)
      })
      .join('; ')
  }

  if (detail && typeof detail === 'object') {
    if (typeof detail.msg === 'string') return detail.msg
    if (typeof detail.message === 'string') return detail.message
    return JSON.stringify(detail)
  }

  if (typeof error?.message === 'string') return error.message

  return fallback
}

export async function withToast(promise, messages) {
  return toast.promise(
    promise,
    {
      loading: messages.loading,
      success: messages.success,
      error: (error) => getErrorMessage(error, messages.error)
    }
  )
}
