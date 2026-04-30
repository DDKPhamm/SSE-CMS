# Frontend - React Application

## Overview

React frontend for the CMS proof-of-concept with:
- Material-UI components (WCAG 2.1 AA compliant)
- Consumer dashboard (problem registration, status tracking)
- Help Desk Agent dashboard (problem assignment)
- Support Person dashboard (assigned problems, status updates)
- Full keyboard navigation and accessibility features

## Setup Instructions

### Prerequisites
- Node.js 18+ and npm

### Installation

```bash
cd frontend
npm install
```

### Development

```bash
npm run dev
```

The app will be available at `http://localhost:3000`

### Build for Production

```bash
npm run build
```

## Accessibility Features

### WCAG 2.1 Level AA Compliance

1. **Keyboard Navigation**
   - All interactive elements are keyboard accessible
   - Tab order is logical
   - Focus indicators are clearly visible

2. **Screen Reader Support**
   - ARIA labels on all interactive elements
   - Proper semantic HTML structure
   - Status announcements for dynamic content

3. **Color Contrast**
   - All text meets 4.5:1 contrast ratio (AA standard)
   - Focus indicators use high contrast colors

4. **Form Accessibility**
   - Required fields marked with aria-required
   - Error messages associated with form fields
   - Labels properly associated with inputs

5. **Skip Links**
   - Skip to main content link for screen readers

## Project Structure

```
src/
├── components/       # Reusable components
│   ├── Layout.jsx
│   ├── PrivateRoute.jsx
│   └── ProblemDetailDialog.jsx
├── contexts/         # React contexts
│   └── AuthContext.jsx
├── pages/            # Page components
│   ├── LoginPage.jsx
│   ├── ConsumerDashboard.jsx
│   ├── AgentDashboard.jsx
│   └── SupportDashboard.jsx
├── App.jsx           # Main app component
├── main.jsx          # Entry point
├── theme.js          # Material-UI theme
└── index.css         # Global styles
```

## API Integration

The frontend communicates with the Django backend via REST API:
- Base URL: `http://localhost:8000`
- Authentication: JWT tokens stored in localStorage
- Axios configured with automatic token injection

## Testing Accessibility

In development mode, `@axe-core/react` is automatically loaded to check for accessibility issues in the browser console.
