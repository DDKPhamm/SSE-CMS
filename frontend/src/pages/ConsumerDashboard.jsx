import { useState, useEffect } from 'react'
import {
  Box,
  Typography,
  Button,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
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
import AddIcon from '@mui/icons-material/Add'
import VisibilityIcon from '@mui/icons-material/Visibility'
import axios from 'axios'
import ProblemDetailDialog from '../components/ProblemDetailDialog'

/**
 * ConsumerDashboard - Problem registration and status tracking.
 * 
 * Accessibility features:
 * - Keyboard navigation for all actions
 * - ARIA labels for buttons and tables
 * - Screen reader announcements for status changes
 * - Focus management in dialogs
 */
function ConsumerDashboard() {
  const [problems, setProblems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [openDialog, setOpenDialog] = useState(false)
  const [selectedProblem, setSelectedProblem] = useState(null)
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    category: 'OTHER',
    priority: 'MEDIUM',
  })

  useEffect(() => {
    fetchProblems()
  }, [])

  const fetchProblems = async () => {
    try {
      setLoading(true)
      const response = await axios.get('/api/problems/')
      setProblems(response.data.results || response.data)
    } catch (err) {
      setError('Failed to load problems. Please try again.')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleOpenDialog = () => {
    setOpenDialog(true)
    setFormData({
      title: '',
      description: '',
      category: 'OTHER',
      priority: 'MEDIUM',
    })
  }

  const handleCloseDialog = () => {
    setOpenDialog(false)
    setFormData({
      title: '',
      description: '',
      category: 'OTHER',
      priority: 'MEDIUM',
    })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    try {
      await axios.post('/api/problems/', {
        title: formData.title,
        description: formData.description,
        category: formData.category,
        priority: formData.priority,
      })
      handleCloseDialog()
      fetchProblems()
      // Announce success to screen readers
      setError('')
    } catch (err) {
      setError('Failed to create problem. Please try again.')
      console.error(err)
    }
  }

  const handleViewProblem = (problem) => {
    setSelectedProblem(problem)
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

  const getPriorityColor = (priority) => {
    const colors = {
      LOW: 'default',
      MEDIUM: 'info',
      HIGH: 'warning',
      URGENT: 'error',
    }
    return colors[priority] || 'default'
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
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1">
          My Problems
        </Typography>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={handleOpenDialog}
          aria-label="Register new problem"
        >
          Register Problem
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} role="alert">
          {error}
        </Alert>
      )}

      <TableContainer component={Paper}>
        <Table aria-label="Problems table">
          <TableHead>
            <TableRow>
              <TableCell>Problem ID</TableCell>
              <TableCell>Title</TableCell>
              <TableCell>Category</TableCell>
              <TableCell>Priority</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Created</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {problems.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} align="center">
                  <Typography variant="body2" color="text.secondary">
                    No problems registered yet. Click "Register Problem" to get started.
                  </Typography>
                </TableCell>
              </TableRow>
            ) : (
              problems.map((problem) => (
                <TableRow key={problem.id} hover>
                  <TableCell>{problem.problem_id}</TableCell>
                  <TableCell>{problem.title}</TableCell>
                  <TableCell>{problem.category}</TableCell>
                  <TableCell>
                    <Chip
                      label={problem.priority}
                      color={getPriorityColor(problem.priority)}
                      size="small"
                    />
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={problem.status}
                      color={getStatusColor(problem.status)}
                      size="small"
                    />
                  </TableCell>
                  <TableCell>
                    {new Date(problem.created_at).toLocaleDateString()}
                  </TableCell>
                  <TableCell>
                    <IconButton
                      onClick={() => handleViewProblem(problem)}
                      aria-label={`View details for problem ${problem.problem_id}`}
                      color="primary"
                    >
                      <VisibilityIcon />
                    </IconButton>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </TableContainer>

      {/* Register Problem Dialog */}
      <Dialog
        open={openDialog}
        onClose={handleCloseDialog}
        maxWidth="sm"
        fullWidth
        aria-labelledby="register-problem-dialog-title"
      >
        <form onSubmit={handleSubmit}>
          <DialogTitle id="register-problem-dialog-title">
            Register New Problem
          </DialogTitle>
          <DialogContent>
            <TextField
              autoFocus
              margin="dense"
              label="Title"
              fullWidth
              required
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              aria-required="true"
              sx={{ mb: 2 }}
            />
            <TextField
              margin="dense"
              label="Description"
              fullWidth
              required
              multiline
              rows={4}
              value={formData.description}
              onChange={(e) =>
                setFormData({ ...formData, description: e.target.value })
              }
              aria-required="true"
              sx={{ mb: 2 }}
            />
            <TextField
              margin="dense"
              label="Category"
              fullWidth
              select
              value={formData.category}
              onChange={(e) =>
                setFormData({ ...formData, category: e.target.value })
              }
              sx={{ mb: 2 }}
            >
              <MenuItem value="BILLING">Billing</MenuItem>
              <MenuItem value="TECHNICAL">Technical</MenuItem>
              <MenuItem value="SERVICE">Service</MenuItem>
              <MenuItem value="ACCOUNT">Account</MenuItem>
              <MenuItem value="OTHER">Other</MenuItem>
            </TextField>
            <TextField
              margin="dense"
              label="Priority"
              fullWidth
              select
              value={formData.priority}
              onChange={(e) =>
                setFormData({ ...formData, priority: e.target.value })
              }
            >
              <MenuItem value="LOW">Low</MenuItem>
              <MenuItem value="MEDIUM">Medium</MenuItem>
              <MenuItem value="HIGH">High</MenuItem>
              <MenuItem value="URGENT">Urgent</MenuItem>
            </TextField>
          </DialogContent>
          <DialogActions>
            <Button onClick={handleCloseDialog} aria-label="Cancel">
              Cancel
            </Button>
            <Button type="submit" variant="contained" aria-label="Submit problem">
              Submit
            </Button>
          </DialogActions>
        </form>
      </Dialog>

      {/* Problem Detail Dialog */}
      {selectedProblem && (
        <ProblemDetailDialog
          problem={selectedProblem}
          open={!!selectedProblem}
          onClose={() => setSelectedProblem(null)}
        />
      )}
    </Box>
  )
}

export default ConsumerDashboard

