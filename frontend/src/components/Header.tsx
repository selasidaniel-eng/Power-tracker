import React from 'react';
import { AppBar, Toolbar, Typography, Button, Box } from '@mui/material';
import { Link, useLocation } from 'react-router-dom';
import PowerIcon from '@mui/icons-material/Power';

const Header: React.FC = () => {
  const location = useLocation();

  return (
    <AppBar position="static">
      <Toolbar>
        <PowerIcon sx={{ mr: 2 }} />
        <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
          Ghana Power Tracker
        </Typography>

        <Box sx={{ display: 'flex', gap: 1 }}>
          <Button
            color="inherit"
            component={Link}
            to="/"
            variant={location.pathname === '/' ? 'outlined' : 'text'}
          >
            Map
          </Button>
          <Button
            color="inherit"
            component={Link}
            to="/report"
            variant={location.pathname === '/report' ? 'outlined' : 'text'}
          >
            Report
          </Button>
          <Button
            color="inherit"
            component={Link}
            to="/admin"
            variant={location.pathname === '/admin' ? 'outlined' : 'text'}
          >
            Admin
          </Button>
          <Button
            color="inherit"
            component={Link}
            to="/simulator"
            variant={location.pathname === '/simulator' ? 'outlined' : 'text'}
          >
            Simulator
          </Button>
        </Box>
      </Toolbar>
    </AppBar>
  );
};

export default Header;