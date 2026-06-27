import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

export default api

// Transactions
export const getTransactions = (params?: Record<string, unknown>) =>
  api.get('/transactions', { params }).then((r) => r.data)
export const createTransaction = (data: unknown) =>
  api.post('/transactions', data).then((r) => r.data)
export const updateTransaction = (id: number, data: unknown) =>
  api.put(`/transactions/${id}`, data).then((r) => r.data)
export const deleteTransaction = (id: number) => api.delete(`/transactions/${id}`)

// Categories
export const getCategories = () => api.get('/categories').then((r) => r.data)
export const createCategory = (data: unknown) => api.post('/categories', data).then((r) => r.data)
export const updateCategory = (id: number, data: unknown) => api.put(`/categories/${id}`, data).then((r) => r.data)
export const deleteCategory = (id: number) => api.delete(`/categories/${id}`)

// Budgets
export const getBudgets = (params?: Record<string, unknown>) =>
  api.get('/budgets', { params }).then((r) => r.data)
export const createBudget = (data: unknown) => api.post('/budgets', data).then((r) => r.data)
export const updateBudget = (id: number, data: unknown) => api.put(`/budgets/${id}`, data).then((r) => r.data)
export const deleteBudget = (id: number) => api.delete(`/budgets/${id}`)

// Analytics
export const getDashboard = (params?: Record<string, unknown>) =>
  api.get('/analytics/dashboard', { params }).then((r) => r.data)
export const getCashflow = (params?: Record<string, unknown>) =>
  api.get('/analytics/cashflow', { params }).then((r) => r.data)
export const getCategoryBreakdown = (params?: Record<string, unknown>) =>
  api.get('/analytics/categories', { params }).then((r) => r.data)
export const getAnalyticsSnapshot = (params?: Record<string, unknown>) =>
  api.get('/analytics/snapshot', { params }).then((r) => r.data)
export const getLatestPeriod = () => api.get('/analytics/latest-period').then((r) => r.data)

// Settings
export const getSettings = () => api.get('/settings').then((r) => r.data)
export const updateTheme = (theme: string) =>
  api.put('/settings/theme', { theme }).then((r) => r.data)
export const createBackup = () => api.post('/backup').then((r) => r.data)
export const getHealth = () => api.get('/health').then((r) => r.data)

// AI Financial Agent
export const getFinancialContext = () => api.get('/ai/context').then((r) => r.data)
export const getHealthScore = () => api.get('/ai/health-score').then((r) => r.data)
export const getAIInsights = () => api.get('/ai/insights').then((r) => r.data)
export const getBudgetAdvice = () => api.get('/ai/budget-advice').then((r) => r.data)
export const sendAIChat = (message: string, mode = 'advisor', stream = false) =>
  api.post('/ai/chat', { message, mode, stream }).then((r) => r.data)
export const clearAIConversation = () => api.delete('/ai/conversation')

// Reports
export const exportCSV = (params?: Record<string, unknown>) =>
  api.get('/reports/csv', { params, responseType: 'blob' })
export const exportExcel = (params?: Record<string, unknown>) =>
  api.get('/reports/excel', { params, responseType: 'blob' })
export const exportPDF = (params?: Record<string, unknown>) =>
  api.get('/reports/pdf', { params, responseType: 'blob' })
