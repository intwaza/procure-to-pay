import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add token to requests
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Handle 401 errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const login = async (username, password) => {
  const response = await api.post('/auth/login/', { username, password })
  const { access, refresh } = response.data
  localStorage.setItem('token', access)
  localStorage.setItem('refresh_token', refresh)
  return response.data
}

export const register = async (userData) => {
  const response = await api.post('/auth/register/', userData)
  return response.data
}

export const getCurrentUser = async () => {
  const response = await api.get('/auth/me/')
  return response.data
}

export const getRequests = async (params = {}) => {
  const response = await api.get('/requests/', { params })
  return response.data
}

export const getRequest = async (id) => {
  const response = await api.get(`/requests/${id}/`)
  return response.data
}

export const createRequest = async (requestData) => {
  const formData = new FormData()
  Object.keys(requestData).forEach((key) => {
    if (key === 'items' && Array.isArray(requestData[key])) {
      formData.append('items', JSON.stringify(requestData[key]))
    } else if (requestData[key] instanceof File) {
      formData.append(key, requestData[key])
    } else if (requestData[key] !== null && requestData[key] !== undefined) {
      formData.append(key, requestData[key])
    }
  })
  const response = await api.post('/requests/', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  return response.data
}

export const updateRequest = async (id, requestData) => {
  const formData = new FormData()
  Object.keys(requestData).forEach((key) => {
    if (key === 'items' && Array.isArray(requestData[key])) {
      formData.append('items', JSON.stringify(requestData[key]))
    } else if (requestData[key] instanceof File) {
      formData.append(key, requestData[key])
    } else if (requestData[key] !== null && requestData[key] !== undefined) {
      formData.append(key, requestData[key])
    }
  })
  const response = await api.patch(`/requests/${id}/`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  return response.data
}

export const approveRequest = async (id, comments = '') => {
  const response = await api.patch(`/requests/${id}/approve/`, { comments })
  return response.data
}

export const rejectRequest = async (id, reason, comments = '') => {
  const response = await api.patch(`/requests/${id}/reject/`, { reason, comments })
  return response.data
}

export const submitReceipt = async (id, receiptFile) => {
  const formData = new FormData()
  formData.append('receipt', receiptFile)
  const response = await api.post(`/requests/${id}/submit_receipt/`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  return response.data
}

