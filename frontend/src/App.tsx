import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import Container from '@mui/material/Container';
import Box from '@mui/material/Box';

import Header from './components/Header';
import MapView from './components/MapView';
import StatusPanel from './components/StatusPanel';
import ReportForm from './components/ReportForm';
import AdminPanel from './components/AdminPanel';
import SimulatorPanel from './components/SimulatorPanel';

const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
  },
});

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router>
        <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
          <Header />
          <Container maxWidth="xl" sx={{ flex: 1, py: 2 }}>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/report" element={<ReportForm />} />
              <Route path="/admin" element={<AdminPanel />} />
              <Route path="/simulator" element={<SimulatorPanel />} />
            </Routes>
          </Container>
        </Box>
      </Router>
    </ThemeProvider>
  );
}

function HomePage() {
  return (
    <Box sx={{ display: 'flex', flexDirection: { xs: 'column', md: 'row' }, gap: 2 }}>
      <Box sx={{ flex: 1 }}>
        <MapView />
      </Box>
      <Box sx={{ width: { xs: '100%', md: 300 } }}>
        <StatusPanel />
      </Box>
    </Box>
  );
}

export default App;