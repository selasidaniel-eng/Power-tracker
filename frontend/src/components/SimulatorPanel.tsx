import React, { useState, useEffect } from 'react';
import {
  Paper,
  Typography,
  Button,
  Box,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  List,
  ListItem,
  ListItemText,
  Alert,
  CircularProgress,
  Divider
} from '@mui/material';
import { PlayArrow, Stop, Refresh } from '@mui/icons-material';
import axios from 'axios';

interface Division {
  id: string;
  name: string;
  region: string;
}

interface SimulationSession {
  id: string;
  name: string;
  status: 'running' | 'stopped' | 'paused';
  parameters: any;
  started_at: string | null;
  stopped_at: string | null;
  reports_generated: number;
  created_at: string;
}

const SimulatorPanel: React.FC = () => {
  const [divisions, setDivisions] = useState<Division[]>([]);
  const [sessions, setSessions] = useState<SimulationSession[]>([]);
  const [loading, setLoading] = useState(false);
  const [activeSession, setActiveSession] = useState<SimulationSession | null>(null);

  const [simulationParams, setSimulationParams] = useState({
    name: '',
    description: '',
    target_divisions: [] as string[],
    duration_hours: 1,
    report_frequency_minutes: 5,
    num_simulated_users: 10,
    outage_probability: 0.3,
    noise_level: 0.1,
    cluster_mode: false,
    rolling_blackouts: false
  });

  useEffect(() => {
    fetchDivisions();
    fetchSessions();
  }, []);

  const fetchDivisions = async () => {
    try {
      const response = await axios.get('/api/v1/divisions');
      setDivisions(response.data);
    } catch (error) {
      console.error('Failed to fetch divisions:', error);
    }
  };

  const fetchSessions = async () => {
    try {
      const response = await axios.get('/api/v1/simulator/sessions');
      setSessions(response.data);
      const running = response.data.find((s: SimulationSession) => s.status === 'running');
      setActiveSession(running || null);
    } catch (error) {
      console.error('Failed to fetch sessions:', error);
    }
  };

  const startSimulation = async () => {
    setLoading(true);
    try {
      const response = await axios.post('/api/v1/simulator/start', simulationParams);
      setActiveSession(response.data);
      fetchSessions();
    } catch (error) {
      console.error('Failed to start simulation:', error);
    } finally {
      setLoading(false);
    }
  };

  const stopSimulation = async () => {
    if (!activeSession) return;

    setLoading(true);
    try {
      await axios.post(`/api/v1/simulator/${activeSession.id}/stop`);
      setActiveSession(null);
      fetchSessions();
    } catch (error) {
      console.error('Failed to stop simulation:', error);
    } finally {
      setLoading(false);
    }
  };

  const resetData = async () => {
    if (!confirm('This will delete all simulator data. Are you sure?')) return;

    setLoading(true);
    try {
      await axios.post('/api/v1/simulator/reset');
      fetchSessions();
    } catch (error) {
      console.error('Failed to reset data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleParamChange = (field: string, value: any) => {
    setSimulationParams(prev => ({ ...prev, [field]: value }));
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'running': return 'success';
      case 'stopped': return 'default';
      case 'paused': return 'warning';
      default: return 'default';
    }
  };

  return (
    <Box sx={{ maxWidth: 1200, mx: 'auto' }}>
      <Typography variant="h5" gutterBottom>
        Outage Simulator
      </Typography>

      <Alert severity="info" sx={{ mb: 3 }}>
        Generate fake outage data for testing, demos, and load validation.
        All simulated reports are clearly tagged as such.
      </Alert>

      <Box sx={{ display: 'flex', gap: 3, flexDirection: { xs: 'column', md: 'row' } }}>
        {/* Simulation Controls */}
        <Paper sx={{ p: 3, flex: 1 }}>
          <Typography variant="h6" gutterBottom>
            Start New Simulation
          </Typography>

          <Box component="form" sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            <TextField
              label="Simulation Name"
              value={simulationParams.name}
              onChange={(e) => handleParamChange('name', e.target.value)}
              required
            />

            <TextField
              label="Description"
              multiline
              rows={2}
              value={simulationParams.description}
              onChange={(e) => handleParamChange('description', e.target.value)}
            />

            <FormControl>
              <InputLabel>Target Divisions</InputLabel>
              <Select
                multiple
                value={simulationParams.target_divisions}
                onChange={(e) => handleParamChange('target_divisions', e.target.value)}
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {(selected as string[]).map((value) => (
                      <Chip key={value} label={value} size="small" />
                    ))}
                  </Box>
                )}
              >
                {divisions.map((division) => (
                  <MenuItem key={division.id} value={division.id}>
                    {division.name} ({division.region})
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <Box sx={{ display: 'flex', gap: 2 }}>
              <TextField
                label="Duration (hours)"
                type="number"
                value={simulationParams.duration_hours}
                onChange={(e) => handleParamChange('duration_hours', parseFloat(e.target.value))}
                inputProps={{ min: 0.1, step: 0.1 }}
              />
              <TextField
                label="Report Frequency (min)"
                type="number"
                value={simulationParams.report_frequency_minutes}
                onChange={(e) => handleParamChange('report_frequency_minutes', parseFloat(e.target.value))}
                inputProps={{ min: 1, step: 1 }}
              />
            </Box>

            <Box sx={{ display: 'flex', gap: 2 }}>
              <TextField
                label="Simulated Users"
                type="number"
                value={simulationParams.num_simulated_users}
                onChange={(e) => handleParamChange('num_simulated_users', parseInt(e.target.value))}
                inputProps={{ min: 1 }}
              />
              <TextField
                label="Outage Probability"
                type="number"
                value={simulationParams.outage_probability}
                onChange={(e) => handleParamChange('outage_probability', parseFloat(e.target.value))}
                inputProps={{ min: 0, max: 1, step: 0.1 }}
              />
            </Box>

            <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 2 }}>
              <Button
                variant="contained"
                color="success"
                startIcon={loading ? <CircularProgress size={20} /> : <PlayArrow />}
                onClick={startSimulation}
                disabled={loading || !simulationParams.name || simulationParams.target_divisions.length === 0}
              >
                Start Simulation
              </Button>

              <Button
                variant="outlined"
                color="error"
                startIcon={<Refresh />}
                onClick={resetData}
                disabled={loading}
              >
                Reset All Data
              </Button>
            </Box>
          </Box>
        </Paper>

        {/* Active Simulation Status */}
        <Paper sx={{ p: 3, flex: 1 }}>
          <Typography variant="h6" gutterBottom>
            Active Simulation
          </Typography>

          {activeSession ? (
            <Box>
              <Typography variant="h6" color="success.main">
                {activeSession.name}
              </Typography>
              <Typography variant="body2" gutterBottom>
                {activeSession.description}
              </Typography>

              <Box sx={{ mt: 2, mb: 2 }}>
                <Chip
                  label={activeSession.status.toUpperCase()}
                  color={getStatusColor(activeSession.status)}
                  sx={{ mr: 1 }}
                />
                <Typography variant="caption" display="block">
                  Reports Generated: {activeSession.reports_generated}
                </Typography>
                {activeSession.started_at && (
                  <Typography variant="caption" display="block">
                    Started: {new Date(activeSession.started_at).toLocaleString()}
                  </Typography>
                )}
              </Box>

              <Button
                variant="contained"
                color="error"
                startIcon={<Stop />}
                onClick={stopSimulation}
                disabled={loading}
                fullWidth
              >
                Stop Simulation
              </Button>
            </Box>
          ) : (
            <Typography variant="body2" color="text.secondary">
              No active simulation
            </Typography>
          )}

          <Divider sx={{ my: 3 }} />

          <Typography variant="h6" gutterBottom>
            Recent Sessions
          </Typography>

          <List dense>
            {sessions.slice(0, 5).map((session) => (
              <ListItem key={session.id}>
                <ListItemText
                  primary={session.name}
                  secondary={
                    <Box>
                      <Typography variant="caption">
                        {session.status} • {session.reports_generated} reports
                      </Typography>
                      <br />
                      <Typography variant="caption">
                        {new Date(session.created_at).toLocaleDateString()}
                      </Typography>
                    </Box>
                  }
                />
              </ListItem>
            ))}
          </List>
        </Paper>
      </Box>
    </Box>
  );
};

export default SimulatorPanel;