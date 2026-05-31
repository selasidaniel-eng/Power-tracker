import React, { useEffect, useState } from 'react';
import {
  Paper,
  Typography,
  List,
  ListItem,
  ListItemText,
  Chip,
  Box,
  Divider,
  Alert
} from '@mui/material';
import { format } from 'date-fns';
import axios from 'axios';

interface DivisionStatus {
  division_id: string;
  name: string;
  region: string;
  status: 'on' | 'off' | 'mixed' | 'unknown';
  confidence: number;
  report_count: number;
  last_report_at: string | null;
  outage_started_at: string | null;
  outage_duration_minutes: number | null;
}

interface StatusSummary {
  total_divisions: number;
  divisions_with_power: number;
  divisions_without_power: number;
  divisions_mixed: number;
  divisions_unknown: number;
  total_reports_today: number;
  last_updated: string;
}

const StatusPanel: React.FC = () => {
  const [summary, setSummary] = useState<StatusSummary | null>(null);
  const [outages, setOutages] = useState<DivisionStatus[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStatusData();
  }, []);

  const fetchStatusData = async () => {
    try {
      const [summaryRes, statusRes] = await Promise.all([
        axios.get('/api/v1/status/summary'),
        axios.get('/api/v1/status')
      ]);

      setSummary(summaryRes.data);

      // Filter for outages only
      const outageDivisions = statusRes.data.filter(
        (d: DivisionStatus) => d.status === 'off' && d.confidence > 0.5
      );
      setOutages(outageDivisions);
    } catch (error) {
      console.error('Failed to fetch status data:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'on': return 'success';
      case 'off': return 'error';
      case 'mixed': return 'warning';
      default: return 'default';
    }
  };

  if (loading) {
    return (
      <Paper sx={{ p: 2 }}>
        <Typography>Loading status...</Typography>
      </Paper>
    );
  }

  return (
    <Paper sx={{ p: 2 }}>
      <Typography variant="h6" gutterBottom>
        System Status
      </Typography>

      <Alert severity="info" sx={{ mb: 2 }}>
        All data is community-reported. Please verify locally.
      </Alert>

      {summary && (
        <Box sx={{ mb: 2 }}>
          <Typography variant="body2" gutterBottom>
            Total Divisions: {summary.total_divisions}
          </Typography>
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mb: 1 }}>
            <Chip
              label={`${summary.divisions_with_power} Online`}
              color="success"
              size="small"
            />
            <Chip
              label={`${summary.divisions_without_power} Outages`}
              color="error"
              size="small"
            />
            <Chip
              label={`${summary.divisions_mixed} Mixed`}
              color="warning"
              size="small"
            />
          </Box>
          <Typography variant="body2" color="text.secondary">
            {summary.total_reports_today} reports today
          </Typography>
          <Typography variant="caption" display="block">
            Last updated: {format(new Date(summary.last_updated), 'HH:mm')}
          </Typography>
        </Box>
      )}

      <Divider sx={{ my: 2 }} />

      <Typography variant="h6" gutterBottom>
        Current Outages
      </Typography>

      {outages.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No confirmed outages at this time.
        </Typography>
      ) : (
        <List dense>
          {outages.map((outage) => (
            <ListItem key={outage.division_id} sx={{ px: 0 }}>
              <ListItemText
                primary={
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Typography variant="body2" fontWeight="bold">
                      {outage.name}
                    </Typography>
                    <Chip
                      label="OUTAGE"
                      color="error"
                      size="small"
                    />
                  </Box>
                }
                secondary={
                  <Box>
                    <Typography variant="caption" display="block">
                      {outage.region}
                    </Typography>
                    {outage.outage_duration_minutes && (
                      <Typography variant="caption" color="error">
                        Duration: {Math.floor(outage.outage_duration_minutes / 60)}h {outage.outage_duration_minutes % 60}m
                      </Typography>
                    )}
                    <Typography variant="caption" display="block">
                      {outage.report_count} reports • {Math.round(outage.confidence * 100)}% confidence
                    </Typography>
                  </Box>
                }
              />
            </ListItem>
          ))}
        </List>
      )}
    </Paper>
  );
};

export default StatusPanel;