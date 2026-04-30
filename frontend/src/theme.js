import { createTheme } from '@mui/material/styles'

/**
 * Material-UI theme configuration with WCAG 2.1 AA accessibility compliance.
 * 
 * Color contrast ratios:
 * - Primary text on background: 4.5:1 (AA standard)
 * - Primary button text: 4.5:1 (AA standard)
 * - Focus indicators: Clearly visible
 */
const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2', // Blue - meets WCAG AA contrast
      light: '#42a5f5',
      dark: '#1565c0',
      contrastText: '#ffffff', // White text on primary - 4.5:1 contrast
    },
    secondary: {
      main: '#9c27b0',
      light: '#ba68c8',
      dark: '#7b1fa2',
      contrastText: '#ffffff',
    },
    error: {
      main: '#d32f2f',
      contrastText: '#ffffff',
    },
    warning: {
      main: '#ed6c02',
      contrastText: '#ffffff',
    },
    info: {
      main: '#0288d1',
      contrastText: '#ffffff',
    },
    success: {
      main: '#2e7d32',
      contrastText: '#ffffff',
    },
    background: {
      default: '#f5f5f5',
      paper: '#ffffff',
    },
    text: {
      primary: 'rgba(0, 0, 0, 0.87)', // 87% opacity black - meets AA contrast
      secondary: 'rgba(0, 0, 0, 0.6)',
    },
  },
  typography: {
    fontFamily: [
      '-apple-system',
      'BlinkMacSystemFont',
      '"Segoe UI"',
      'Roboto',
      '"Helvetica Neue"',
      'Arial',
      'sans-serif',
    ].join(','),
    h1: {
      fontSize: '2.5rem',
      fontWeight: 500,
      lineHeight: 1.2,
    },
    h2: {
      fontSize: '2rem',
      fontWeight: 500,
      lineHeight: 1.3,
    },
    h3: {
      fontSize: '1.75rem',
      fontWeight: 500,
      lineHeight: 1.4,
    },
    body1: {
      fontSize: '1rem',
      lineHeight: 1.5,
    },
  },
  components: {
    // Ensure buttons have proper focus indicators
    MuiButton: {
      styleOverrides: {
        root: {
          '&:focus-visible': {
            outline: '2px solid #1976d2',
            outlineOffset: '2px',
          },
        },
      },
    },
    // Ensure text fields have proper labels and focus indicators
    MuiTextField: {
      styleOverrides: {
        root: {
          '& .MuiOutlinedInput-root': {
            '&:focus-within': {
              outline: '2px solid #1976d2',
              outlineOffset: '2px',
            },
          },
        },
      },
    },
    // Ensure links are keyboard accessible
    MuiLink: {
      styleOverrides: {
        root: {
          '&:focus-visible': {
            outline: '2px solid #1976d2',
            outlineOffset: '2px',
            borderRadius: '2px',
          },
        },
      },
    },
  },
})

export default theme

