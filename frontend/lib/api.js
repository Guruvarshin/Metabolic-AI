import axios from 'axios'

let authToken = null

export function setAuthToken(token) {
  authToken = token
}

export const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api',
  headers: { 'Content-Type': 'application/json' }
})

apiClient.interceptors.request.use((config) => {
  if (authToken) config.headers.Authorization = `Bearer ${authToken}`
  return config
})

export const api = {
  session: () => apiClient.post('/auth/session').then((r) => r.data),
  deleteAccount: () => apiClient.delete('/account').then((r) => r.data),
  getProfile: () => apiClient.get('/profile').then((r) => r.data),
  updateProfile: (payload) => apiClient.put('/profile', payload).then((r) => r.data),
  deleteProfile: () => apiClient.delete('/profile').then((r) => r.data),
  createPlan: (payload) => apiClient.post('/onboarding/plan', payload).then((r) => r.data),

  parseFood: (input_text) => apiClient.post('/food/parse', { input_text }).then((r) => r.data),
  listFood: (days = 14) => apiClient.get('/food/entries', { params: { days } }).then((r) => r.data),
  createFood: (payload) => apiClient.post('/food/entries', payload).then((r) => r.data),
  updateFood: (id, payload) => apiClient.put(`/food/entries/${id}`, payload).then((r) => r.data),
  deleteFood: (id) => apiClient.delete(`/food/entries/${id}`).then((r) => r.data),
  recalcFood: (payload) => apiClient.post('/food/recalculate', payload).then((r) => r.data),

  parseExercise: (input_text) => apiClient.post('/exercise/parse', { input_text }).then((r) => r.data),
  listExercise: (days = 14) => apiClient.get('/exercise/entries', { params: { days } }).then((r) => r.data),
  createExercise: (payload) => apiClient.post('/exercise/entries', payload).then((r) => r.data),
  updateExercise: (id, payload) => apiClient.put(`/exercise/entries/${id}`, payload).then((r) => r.data),
  deleteExercise: (id) => apiClient.delete(`/exercise/entries/${id}`).then((r) => r.data),
  recalcExercise: (payload) => apiClient.post('/exercise/recalculate', payload).then((r) => r.data),

  getSummary: (date) => apiClient.get('/stats/summary', { params: { date } }).then((r) => r.data),
  getHistory: (days = 30) => apiClient.get('/stats/history', { params: { days } }).then((r) => r.data),
  logWeight: (payload) => apiClient.post('/stats/weight', payload).then((r) => r.data),
  listRewards: () => apiClient.get('/rewards').then((r) => r.data)
}
