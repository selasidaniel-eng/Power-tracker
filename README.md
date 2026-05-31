# Ghana Power Outage Tracker

A real-time power outage monitoring system for Ghana using crowdsourced data from community reports.

## Overview

This platform provides live, reliable updates on power outages across Ghana's ECG operational divisions. Users can report outages and restorations, view real-time status on an interactive map, and subscribe to alerts.

**Key Features:**
- Crowdsourced outage reporting with GPS location
- Real-time status aggregation with confidence scoring
- Interactive map visualization
- Alert system for subscribed users
- Admin panel for system management
- Built-in outage simulator for testing and demos
- Maintenance event announcements

## Architecture

### Backend (FastAPI + Python)
- **Framework:** FastAPI with async PostgreSQL
- **Database:** PostgreSQL with PostGIS for geospatial data
- **Cache:** Redis for real-time updates and caching
- **WebSocket:** Real-time status updates
- **Authentication:** JWT-based (optional for MVP)

### Frontend (React)
- **Framework:** React with TypeScript
- **Mapping:** Leaflet for interactive maps
- **UI:** Material-UI components
- **Real-time:** WebSocket connections for live updates

### Data Model
- **Reports:** User-submitted outage/restoration reports
- **Divisions:** ECG operational areas with polygons
- **Status:** Aggregated power status per division
- **Subscriptions:** User alert preferences
- **Maintenance:** Planned outage announcements

## Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- PostgreSQL 12+ with PostGIS
- Redis (optional, for production)

### Backend Setup

1. **Create virtual environment:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up database:**
```bash
# Create PostgreSQL database with PostGIS
createdb power_tracker
psql power_tracker -c "CREATE EXTENSION postgis;"

# Initialize with sample data
python -m database.init_db
```

4. **Run the backend:**
```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

1. **Install dependencies:**
```bash
cd frontend
npm install
```

2. **Start development server:**
```bash
npm start
```

The application will be available at `http://localhost:3000`

## API Documentation

Once running, visit `http://localhost:8000/docs` for interactive API documentation.

### Key Endpoints

- `POST /api/v1/reports` - Submit outage report
- `GET /api/v1/status` - Get all division statuses
- `GET /api/v1/status/{division_id}` - Get specific division status
- `POST /api/v1/simulator/start` - Start outage simulation
- `GET /api/v1/divisions` - List all divisions

## Simulator

The built-in simulator generates fake outage data for testing and demonstrations:

```bash
# Start a simulation via API
curl -X POST http://localhost:8000/api/v1/simulator/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Simulation",
    "target_divisions": ["ACC-01", "ASH-01"],
    "duration_hours": 2,
    "num_simulated_users": 20
  }'
```

## Deployment

### Docker (Recommended)

```dockerfile
# Backend Dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost/power_tracker
REDIS_URL=redis://localhost:6379

# Security
SECRET_KEY=your-secret-key-here

# Quorum settings
OUTAGE_QUORUM_THRESHOLD=5
RESTORE_QUORUM_THRESHOLD=5
QUORUM_TIME_WINDOW_MINUTES=10
```

## Data Quality & Trust

- **Quorum Rules:** ≥5 reports within 10 minutes trigger status change
- **Trust Weight:** User reputation affects report credibility
- **Time Decay:** Older reports have reduced influence
- **Location Validation:** GPS coordinates validated against division boundaries
- **Admin Override:** Manual status corrections possible

## Legal & Transparency

- All data clearly labeled as "community-reported"
- No ECG branding without official agreement
- Full audit logging of admin actions
- User privacy: individual locations never exposed
- Data retention: reports auto-cleaned after 90 days

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Submit a pull request

## License

This project is open source. See LICENSE file for details.

## Support

For questions or issues:
- Create an issue on GitHub
- Contact the development team

---

**Disclaimer:** This system provides community-reported data only. Always verify power status locally and contact ECG for official information.