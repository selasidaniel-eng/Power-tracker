import React, { useEffect, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from 'react-leaflet';
import { Paper, Typography, Chip, Box } from '@mui/material';
import { format } from 'date-fns';
import axios from 'axios';
import 'leaflet/dist/leaflet.css';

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
  center_lat: number;
  center_lng: number;
}

const MapView: React.FC = () => {
  const [divisions, setDivisions] = useState<DivisionStatus[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDivisionStatus();
  }, []);

  const fetchDivisionStatus = async () => {
    try {
      const response = await axios.get('/api/v1/status');
      setDivisions(response.data);
    } catch (error) {
      console.error('Failed to fetch division status:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string, confidence: number) => {
    if (status === 'on') return '#4caf50'; // Green
    if (status === 'off') return '#f44336'; // Red
    if (status === 'mixed') return '#ff9800'; // Orange
    return '#9e9e9e'; // Grey for unknown
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'on': return 'Power On';
      case 'off': return 'Outage';
      case 'mixed': return 'Mixed';
      default: return 'Unknown';
    }
  };

  if (loading) {
    return (
      <Paper sx={{ p: 2, height: 400, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <Typography>Loading map...</Typography>
      </Paper>
    );
  }

  return (
    <Paper sx={{ p: 2, height: 600 }}>
      <Typography variant="h6" gutterBottom>
        Ghana Power Status Map
      </Typography>
      <Typography variant="body2" color="text.secondary" gutterBottom>
        Real-time status based on community reports. All data is crowdsourced and should be verified.
      </Typography>

      <MapContainer
        center={[7.5, -1.0]} // Center of Ghana
        zoom={7}
        style={{ height: '500px', width: '100%' }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {divisions.map((division) => (
          <CircleMarker
            key={division.division_id}
            center={[division.center_lat, division.center_lng]}
            radius={Math.max(8, Math.min(20, division.report_count / 2))}
            fillColor={getStatusColor(division.status, division.confidence)}
            color={getStatusColor(division.status, division.confidence)}
            weight={2}
            opacity={0.8}
            fillOpacity={0.6}
          >
            <Popup>
              <Box sx={{ minWidth: 200 }}>
                <Typography variant="h6">{division.name}</Typography>
                <Typography variant="body2" color="text.secondary">
                  {division.region}
                </Typography>

                <Box sx={{ mt: 1, mb: 1 }}>
                  <Chip
                    label={getStatusLabel(division.status)}
                    size="small"
                    sx={{
                      backgroundColor: getStatusColor(division.status, division.confidence),
                      color: 'white'
                    }}
                  />
                  {division.confidence > 0 && (
                    <Typography variant="caption" display="block">
                      Confidence: {Math.round(division.confidence * 100)}%
                    </Typography>
                  )}
                </Box>

                <Typography variant="body2">
                  Reports: {division.report_count}
                </Typography>

                {division.last_report_at && (
                  <Typography variant="body2">
                    Last Update: {format(new Date(division.last_report_at), 'MMM dd, HH:mm')}
                  </Typography>
                )}

                {division.outage_duration_minutes && division.status === 'off' && (
                  <Typography variant="body2" color="error">
                    Outage Duration: {Math.floor(division.outage_duration_minutes / 60)}h {division.outage_duration_minutes % 60}m
                  </Typography>
                )}
              </Box>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </Paper>
  );
};

export default MapView;