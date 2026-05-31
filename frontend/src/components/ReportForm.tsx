import React, { useState, useEffect } from 'react';
import {
  Paper,
  Typography,
  TextField,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Box,
  Alert,
  Checkbox,
  FormControlLabel,
  CircularProgress
} from '@mui/material';
import axios from 'axios';

interface Division {
  id: string;
  name: string;
  region: string;
}

const ReportForm: React.FC = () => {
  const [divisions, setDivisions] = useState<Division[]>([]);
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [formData, setFormData] = useState({
    division_id: '',
    status_type: '',
    latitude: '',
    longitude: '',
    notes: '',
    anonymous: true
  });

  useEffect(() => {
    fetchDivisions();
    getCurrentLocation();
  }, []);

  const fetchDivisions = async () => {
    try {
      const response = await axios.get('/api/v1/divisions');
      setDivisions(response.data);
    } catch (error) {
      console.error('Failed to fetch divisions:', error);
    }
  };

  const getCurrentLocation = () => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setFormData(prev => ({
            ...prev,
            latitude: position.coords.latitude.toFixed(6),
            longitude: position.coords.longitude.toFixed(6)
          }));
        },
        (error) => {
          console.error('Error getting location:', error);
        }
      );
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const reportData = {
        ...formData,
        latitude: parseFloat(formData.latitude),
        longitude: parseFloat(formData.longitude)
      };

      await axios.post('/api/v1/reports', reportData);
      setSubmitted(true);

      // Reset form
      setFormData({
        division_id: '',
        status_type: '',
        latitude: '',
        longitude: '',
        notes: '',
        anonymous: true
      });

    } catch (error: any) {
      setError(error.response?.data?.detail || 'Failed to submit report');
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  if (submitted) {
    return (
      <Paper sx={{ p: 3, textAlign: 'center' }}>
        <Typography variant="h5" color="success.main" gutterBottom>
          Report Submitted Successfully!
        </Typography>
        <Typography variant="body1" gutterBottom>
          Thank you for helping keep the community informed.
        </Typography>
        <Button
          variant="contained"
          onClick={() => setSubmitted(false)}
          sx={{ mt: 2 }}
        >
          Submit Another Report
        </Button>
      </Paper>
    );
  }

  return (
    <Paper sx={{ p: 3, maxWidth: 600, mx: 'auto' }}>
      <Typography variant="h5" gutterBottom>
        Report Power Status
      </Typography>

      <Alert severity="info" sx={{ mb: 3 }}>
        Help your community by reporting power outages or restorations.
        All reports are anonymous by default.
      </Alert>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Box component="form" onSubmit={handleSubmit}>
        <FormControl fullWidth margin="normal" required>
          <InputLabel>ECG Division</InputLabel>
          <Select
            value={formData.division_id}
            onChange={(e) => handleInputChange('division_id', e.target.value)}
          >
            {divisions.map((division) => (
              <MenuItem key={division.id} value={division.id}>
                {division.name} ({division.region})
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        <FormControl fullWidth margin="normal" required>
          <InputLabel>Status</InputLabel>
          <Select
            value={formData.status_type}
            onChange={(e) => handleInputChange('status_type', e.target.value)}
          >
            <MenuItem value="off">Power is OUT</MenuItem>
            <MenuItem value="on">Power is BACK ON</MenuItem>
          </Select>
        </FormControl>

        <Box sx={{ display: 'flex', gap: 2, mt: 2, mb: 2 }}>
          <TextField
            fullWidth
            label="Latitude"
            type="number"
            value={formData.latitude}
            onChange={(e) => handleInputChange('latitude', e.target.value)}
            required
            inputProps={{ step: 0.000001 }}
          />
          <TextField
            fullWidth
            label="Longitude"
            type="number"
            value={formData.longitude}
            onChange={(e) => handleInputChange('longitude', e.target.value)}
            required
            inputProps={{ step: 0.000001 }}
          />
        </Box>

        <Button
          variant="outlined"
          onClick={getCurrentLocation}
          sx={{ mb: 2 }}
        >
          Use Current Location
        </Button>

        <TextField
          fullWidth
          multiline
          rows={3}
          label="Notes (optional)"
          value={formData.notes}
          onChange={(e) => handleInputChange('notes', e.target.value)}
          placeholder="Any additional details about the outage..."
          sx={{ mb: 2 }}
        />

        <FormControlLabel
          control={
            <Checkbox
              checked={formData.anonymous}
              onChange={(e) => handleInputChange('anonymous', e.target.checked)}
            />
          }
          label="Submit anonymously"
          sx={{ mb: 3 }}
        />

        <Button
          type="submit"
          variant="contained"
          fullWidth
          size="large"
          disabled={loading}
        >
          {loading ? <CircularProgress size={24} /> : 'Submit Report'}
        </Button>
      </Box>
    </Paper>
  );
};

export default ReportForm;