import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './contexts/AuthContext'
import PrivateRoute from './components/PrivateRoute'
import Layout from './components/Layout'
import LoginPage from './pages/LoginPage'
import ConsumerDashboard from './pages/ConsumerDashboard'
import AgentDashboard from './pages/AgentDashboard'
import SupportDashboard from './pages/SupportDashboard'

/**
 * Main App component with routing.
 * 
 * Accessibility: All routes are keyboard navigable via React Router.
 */
function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <PrivateRoute>
              <Layout />
            </PrivateRoute>
          }
        >
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<ConsumerDashboard />} />
          <Route path="agent" element={<AgentDashboard />} />
          <Route path="support" element={<SupportDashboard />} />
        </Route>
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </AuthProvider>
  )
}

export default App

