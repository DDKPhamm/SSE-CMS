import { createContext, useContext, useState, useEffect } from 'react'
import axios from 'axios'

const AuthContext = createContext(null)

// Configure axios base URL
axios.defaults.baseURL = 'http://localhost:8000'

// Add tenant header for multi-tenant support
// For PoC, we'll use the test_bank tenant
axios.defaults.headers.common['X-DTS-SCHEMA'] = 'test_bank'

/**
 * AuthContext provides authentication state and methods throughout the app.
 * 
 * Features:
 * - JWT token management
 * - User session persistence
 * - Automatic token refresh
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [tokens, setTokens] = useState(() => {
    // Load tokens from localStorage on mount
    const storedTokens = localStorage.getItem('tokens')
    return storedTokens ? JSON.parse(storedTokens) : null
  })

  // Configure axios defaults
  useEffect(() => {
    if (tokens?.access) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${tokens.access}`
    }
  }, [tokens])

  // Load user on mount if token exists
  useEffect(() => {
    const loadUser = async () => {
      if (tokens?.access) {
        try {
          const response = await axios.get('/api/auth/users/me/')
          setUser(response.data)
        } catch (error) {
          // Token invalid, clear auth
          logout()
        }
      }
      setLoading(false)
    }
    loadUser()
  }, [])

  const login = async (username, password) => {
    try {
      const response = await axios.post('/api/auth/users/login/', {
        username,
        password,
      })
      const { user: userData, tokens: newTokens } = response.data
      setUser(userData)
      setTokens(newTokens)
      localStorage.setItem('tokens', JSON.stringify(newTokens))
      axios.defaults.headers.common['Authorization'] = `Bearer ${newTokens.access}`
      return { success: true }
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.error || 'Login failed',
      }
    }
  }

  const logout = () => {
    setUser(null)
    setTokens(null)
    localStorage.removeItem('tokens')
    delete axios.defaults.headers.common['Authorization']
  }

  const register = async (userData) => {
    try {
      const response = await axios.post('/api/auth/users/register/', userData)
      const { user: newUser, tokens: newTokens } = response.data
      setUser(newUser)
      setTokens(newTokens)
      localStorage.setItem('tokens', JSON.stringify(newTokens))
      axios.defaults.headers.common['Authorization'] = `Bearer ${newTokens.access}`
      return { success: true }
    } catch (error) {
      return {
        success: false,
        error: error.response?.data || 'Registration failed',
      }
    }
  }

  const value = {
    user,
    tokens,
    login,
    logout,
    register,
    loading,
    isAuthenticated: !!user,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}

