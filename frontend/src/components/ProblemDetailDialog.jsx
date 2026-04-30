import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Typography,
  Box,
  Chip,
  Divider,
  List,
  ListItem,
  ListItemText,
} from '@mui/material'

/**
 * ProblemDetailDialog - Shows detailed problem information and history.
 * 
 * Accessibility features:
 * - Proper dialog structure with ARIA labels
 * - Keyboard navigation
 * - Screen reader friendly content
 */
function ProblemDetailDialog({ problem, open, onClose }) {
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

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
      aria-labelledby="problem-detail-dialog-title"
    >
      <DialogTitle id="problem-detail-dialog-title">
        Problem Details: {problem.problem_id}
      </DialogTitle>
      <DialogContent>
        <Box sx={{ mb: 2 }}>
          <Typography variant="h6" gutterBottom>
            {problem.title}
          </Typography>
          <Box sx={{ display: 'flex', gap: 1, mb: 2 }}>
            <Chip
              label={problem.status}
              color={getStatusColor(problem.status)}
              size="small"
            />
            <Chip
              label={problem.priority}
              color={getPriorityColor(problem.priority)}
              size="small"
            />
            <Chip label={problem.category} size="small" />
          </Box>
        </Box>

        <Divider sx={{ my: 2 }} />

        <Typography variant="subtitle2" gutterBottom>
          Description
        </Typography>
        <Typography variant="body2" color="text.secondary" paragraph>
          {problem.description}
        </Typography>

        {problem.assigned_to_name && (
          <>
            <Typography variant="subtitle2" gutterBottom sx={{ mt: 2 }}>
              Assigned To
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {problem.assigned_to_name}
            </Typography>
          </>
        )}

        {problem.resolution_notes && (
          <>
            <Typography variant="subtitle2" gutterBottom sx={{ mt: 2 }}>
              Resolution Notes
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {problem.resolution_notes}
            </Typography>
          </>
        )}

        {problem.history && problem.history.length > 0 && (
          <>
            <Divider sx={{ my: 2 }} />
            <Typography variant="subtitle2" gutterBottom>
              History
            </Typography>
            <List dense>
              {problem.history.map((entry, index) => (
                <ListItem key={index}>
                  <ListItemText
                    primary={entry.action}
                    secondary={`${new Date(entry.created_at).toLocaleString()} - ${
                      entry.notes || ''
                    }`}
                  />
                </ListItem>
              ))}
            </List>
          </>
        )}

        <Typography variant="caption" color="text.secondary" sx={{ mt: 2, display: 'block' }}>
          Created: {new Date(problem.created_at).toLocaleString()}
        </Typography>
        {problem.updated_at && (
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
            Updated: {new Date(problem.updated_at).toLocaleString()}
          </Typography>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} aria-label="Close dialog">
          Close
        </Button>
      </DialogActions>
    </Dialog>
  )
}

export default ProblemDetailDialog

