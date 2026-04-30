import { useState, useEffect } from 'react'
import {
  Box,
  Typography,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  MenuItem,
  Alert,
  CircularProgress,
  IconButton,
} from '@mui/material'
import AssignmentIcon from '@mui/icons-material/Assignment'
import VisibilityIcon from '@mui/icons-material/Visibility'
import axios from 'axios'
import ProblemDetailDialog from '../components/ProblemDetailDialog'

/**
 * AgentDashboard - Help desk agent dashboard for problem assignment.
 * 
 * Accessibility features:
 * - Keyboard navigation
 * - ARIA labels for all actions
 * - Screen reader announcements
 */
function AgentDashboard() {
  const [problems, setProblems] = useState([])
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [assignDialogOpen, setAssignDialogOpen] = useState(false)
  const [selectedProblem, setSelectedProblem] = useState(null)
  const [selectedUser, setSelectedUser] = useState('')
  const [viewDialogOpen, setViewDialogOpen] = useState(false)
  const [viewProblem, setViewProblem] = useState(null)

  useEffect(() => {
    fetchProblems()
    fetchUsers()
  }, [])

  const fetchProblems = async () => {
    try {
      setLoading(true)
      const response = await axios.get('/api/problems/')
      setProblems(response.data.results || response.data)
    } catch (err) {
      setError('Failed to load problems.')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const fetchUsers = async () => {
    try {
      const response = await axios.get('/api/auth/users/')
      // Filter for support persons and agents
      const allUsers = response.data.results || response.data || []
      const supportUsers = allUsers.filter(
        (u) => u.role === 'SUPPORT_PERSON' || u.role === 'HELP_DESK_AGENT'
      )
      setUsers(supportUsers)
    } catch (err) {
      console.error('Failed to load users:', err)
    }
  }

  const handleAssignClick = (problem) => {
    setSelectedProblem(problem)
    setAssignDialogOpen(true)
    setSelectedUser('')
  }

  const handleAssign = async () => {
    if (!selectedUser) {
      setError('Please select a user to assign.')
      return
    }

    try {
      await axios.post(`/api/problems/${selectedProblem.id}/assign/`, {
        assigned_to_id: selectedUser,
      })
      setSuccess('Problem assigned successfully!')
      setAssignDialogOpen(false)
      setSelectedProblem(null)
      setSelectedUser('')
      fetchProblems()
      setTimeout(() => setSuccess(''), 3000)
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to assign problem.')
      console.error(err)
    }
  }

  const handleViewProblem = (problem) => {
    setViewProblem(problem)
    setViewDialogOpen(true)
  }

  const getStatusColor = (status) => {
    const colors = {
      NEW: 'default',
      ASSIGNED: 'info',
      IN_PROGRESS: 'warning',
      RESOLVED: 'success',
      CLOSED: 'default',
    }
    return colors[status] || 'default'
  }

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress aria-label="Loading problems" />
      </Box>
    )
  }

  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Agent Dashboard
      </Typography>
      <Typography variant="body1" color="text.secondary" paragraph>
        View and assign problems to support staff.
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} role="alert" onClose={() => setError('')}>
          {error}
        </Alert>
      )}

      {success && (
        <Alert severity="success" sx={{ mb: 2 }} role="alert" onClose={() => setSuccess('')}>
          {success}
        </Alert>
      )}

      <TableContainer component={Paper}>
        <Table aria-label="Problems table">
          <TableHead>
            <TableRow>
              <TableCell>Problem ID</TableCell>
              <TableCell>Title</TableCell>
              <TableCell>Consumer</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Assigned To</TableCell>
              <TableCell>Created</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {problems.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} align="center">
                  <Typography variant="body2" color="text.secondary">
                    No problems available.
                  </Typography>
                </TableCell>
              </TableRow>
            ) : (
              problems.map((problem) => (
                <TableRow key={problem.id} hover>
                  <TableCell>{problem.problem_id}</TableCell>
                  <TableCell>{problem.title}</TableCell>
                  <TableCell>{problem.consumer_name || 'N/A'}</TableCell>
                  <TableCell>
                    <Chip
                      label={problem.status}
                      color={getStatusColor(problem.status)}
                      size="small"
                    />
                  </TableCell>
                  <TableCell>
                    {problem.assigned_to_name || 'Unassigned'}
                  </TableCell>
                  <TableCell>
                    {new Date(problem.created_at).toLocaleDateString()}
                  </TableCell>
                  <TableCell>
                    <IconButton
                      onClick={() => handleViewProblem(problem)}
                      aria-label={`View details for problem ${problem.problem_id}`}
                      size="small"
                      sx={{ mr: 1 }}
                    >
                      <VisibilityIcon />
                    </IconButton>
                    {problem.status === 'NEW' && (
                      <Button
                        variant="outlined"
                        size="small"
                        startIcon={<AssignmentIcon />}
                        onClick={() => handleAssignClick(problem)}
                        aria-label={`Assign problem ${problem.problem_id}`}
                      >
                        Assign
                      </Button>
                    )}
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </TableContainer>

      {/* Assign Dialog */}
      <Dialog
        open={assignDialogOpen}
        onClose={() => setAssignDialogOpen(false)}
        maxWidth="sm"
        fullWidth
        aria-labelledby="assign-dialog-title"
      >
        <DialogTitle id="assign-dialog-title">
          Assign Problem: {selectedProblem?.problem_id}
        </DialogTitle>
        <DialogContent>
          <TextField
            margin="dense"
            label="Assign To"
            fullWidth
            select
            value={selectedUser}
            onChange={(e) => setSelectedUser(e.target.value)}
            sx={{ mt: 2 }}
            aria-label="Select user to assign problem"
          >
            {users.map((user) => (
              <MenuItem key={user.id} value={user.id}>
                {user.first_name} {user.last_name} ({user.role})
              </MenuItem>
            ))}
          </TextField>
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => setAssignDialogOpen(false)}
            aria-label="Cancel assignment"
          >
            Cancel
          </Button>
          <Button
            onClick={handleAssign}
            variant="contained"
            aria-label="Confirm assignment"
          >
            Assign
          </Button>
        </DialogActions>
      </Dialog>

      {/* View Problem Dialog */}
      {viewProblem && (
        <ProblemDetailDialog
          problem={viewProblem}
          open={viewDialogOpen}
          onClose={() => {
            setViewDialogOpen(false)
            setViewProblem(null)
          }}
        />
      )}
    </Box>
  )
}

export default AgentDashboard

