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
import UpdateIcon from '@mui/icons-material/Update'
import VisibilityIcon from '@mui/icons-material/Visibility'
import axios from 'axios'
import ProblemDetailDialog from '../components/ProblemDetailDialog'

/**
 * SupportDashboard - Support person dashboard for assigned problems and status updates.
 * 
 * Accessibility features:
 * - Keyboard navigation
 * - ARIA labels
 * - Screen reader support
 */
function SupportDashboard() {
  const [problems, setProblems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [updateDialogOpen, setUpdateDialogOpen] = useState(false)
  const [selectedProblem, setSelectedProblem] = useState(null)
  const [status, setStatus] = useState('')
  const [resolutionNotes, setResolutionNotes] = useState('')
  const [viewDialogOpen, setViewDialogOpen] = useState(false)
  const [viewProblem, setViewProblem] = useState(null)

  useEffect(() => {
    fetchProblems()
  }, [])

  const fetchProblems = async () => {
    try {
      setLoading(true)
      const response = await axios.get('/api/problems/')
      // Filter for assigned problems
      const assignedProblems =
        response.data.results?.filter((p) => p.assigned_to_name) || response.data.filter((p) => p.assigned_to_name) || []
      setProblems(assignedProblems)
    } catch (err) {
      setError('Failed to load problems.')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleUpdateClick = (problem) => {
    setSelectedProblem(problem)
    setStatus(problem.status)
    setResolutionNotes(problem.resolution_notes || '')
    setUpdateDialogOpen(true)
  }

  const handleUpdate = async () => {
    try {
      await axios.patch(`/api/problems/${selectedProblem.id}/update_status/`, {
        status: status,
        resolution_notes: resolutionNotes,
      })
      setSuccess('Problem status updated successfully!')
      setUpdateDialogOpen(false)
      setSelectedProblem(null)
      fetchProblems()
      setTimeout(() => setSuccess(''), 3000)
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to update problem.')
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
        <CircularProgress aria-label="Loading assigned problems" />
      </Box>
    )
  }

  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Support Dashboard
      </Typography>
      <Typography variant="body1" color="text.secondary" paragraph>
        View assigned problems and update their status.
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
        <Table aria-label="Assigned problems table">
          <TableHead>
            <TableRow>
              <TableCell>Problem ID</TableCell>
              <TableCell>Title</TableCell>
              <TableCell>Consumer</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Created</TableCell>
              <TableCell>Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {problems.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} align="center">
                  <Typography variant="body2" color="text.secondary">
                    No assigned problems.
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
                    <Button
                      variant="outlined"
                      size="small"
                      startIcon={<UpdateIcon />}
                      onClick={() => handleUpdateClick(problem)}
                      aria-label={`Update status for problem ${problem.problem_id}`}
                    >
                      Update
                    </Button>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </TableContainer>

      {/* Update Status Dialog */}
      <Dialog
        open={updateDialogOpen}
        onClose={() => setUpdateDialogOpen(false)}
        maxWidth="sm"
        fullWidth
        aria-labelledby="update-status-dialog-title"
      >
        <DialogTitle id="update-status-dialog-title">
          Update Problem Status: {selectedProblem?.problem_id}
        </DialogTitle>
        <DialogContent>
          <TextField
            margin="dense"
            label="Status"
            fullWidth
            select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            sx={{ mt: 2 }}
            aria-label="Select problem status"
          >
            <MenuItem value="ASSIGNED">Assigned</MenuItem>
            <MenuItem value="IN_PROGRESS">In Progress</MenuItem>
            <MenuItem value="RESOLVED">Resolved</MenuItem>
            <MenuItem value="CLOSED">Closed</MenuItem>
          </TextField>
          <TextField
            margin="dense"
            label="Resolution Notes"
            fullWidth
            multiline
            rows={4}
            value={resolutionNotes}
            onChange={(e) => setResolutionNotes(e.target.value)}
            sx={{ mt: 2 }}
            aria-label="Enter resolution notes"
          />
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => setUpdateDialogOpen(false)}
            aria-label="Cancel update"
          >
            Cancel
          </Button>
          <Button
            onClick={handleUpdate}
            variant="contained"
            aria-label="Confirm status update"
          >
            Update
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

export default SupportDashboard

