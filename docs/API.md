# API Documentation

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication

Most endpoints are public. Admin endpoints require authentication.

## Reports API

### Submit Report
```http
POST /reports
```

**Request Body:**
```json
{
  "division_id": "ACC-01",
  "status_type": "off",
  "latitude": 5.6037,
  "longitude": -0.1870,
  "accuracy": 10.0,
  "notes": "Power went out suddenly",
  "anonymous": true
}
```

**Response:**
```json
{
  "id": "uuid",
  "division_id": "ACC-01",
  "status_type": "off",
  "latitude": 5.6037,
  "longitude": -0.1870,
  "notes": "Power went out suddenly",
  "source_type": "user",
  "trust_weight": 1.0,
  "created_at": "2023-12-24T10:00:00Z"
}
```

### Get Reports
```http
GET /reports
```

**Query Parameters:**
- `division_id` (optional)
- `status_type` (optional)
- `limit` (default: 100)
- `offset` (default: 0)

## Status API

### Get All Division Status
```http
GET /status
```

**Response:**
```json
[
  {
    "division_id": "ACC-01",
    "name": "Accra Central",
    "region": "Greater Accra",
    "status": "off",
    "confidence": 0.8,
    "report_count": 12,
    "last_report_at": "2023-12-24T10:00:00Z",
    "outage_started_at": "2023-12-24T09:30:00Z",
    "outage_duration_minutes": 45,
    "center_lat": 5.6037,
    "center_lng": -0.1870
  }
]
```

### Get Division Status
```http
GET /status/{division_id}
```

### Refresh Division Status
```http
POST /status/{division_id}/refresh
```

### Get Status Summary
```http
GET /status/summary
```

**Response:**
```json
{
  "total_divisions": 20,
  "divisions_with_power": 15,
  "divisions_without_power": 3,
  "divisions_mixed": 1,
  "divisions_unknown": 1,
  "total_reports_today": 45,
  "last_updated": "2023-12-24T10:00:00Z"
}
```

## Divisions API

### Get Divisions
```http
GET /divisions
```

**Query Parameters:**
- `region` (optional)

### Get Division
```http
GET /divisions/{division_id}
```

### Create Division (Admin)
```http
POST /divisions
```

### Update Division (Admin)
```http
PUT /divisions/{division_id}
```

### Delete Division (Admin)
```http
DELETE /divisions/{division_id}
```

### Get Regions
```http
GET /divisions/regions
```

## Subscriptions API

### Create Subscription
```http
POST /subscriptions
```

**Request Body:**
```json
{
  "division_id": "ACC-01",
  "alert_channels": ["email", "sms"]
}
```

### Get User Subscriptions
```http
GET /subscriptions
```

### Update Subscription
```http
PUT /subscriptions/{subscription_id}
```

### Delete Subscription
```http
DELETE /subscriptions/{subscription_id}
```

## Simulator API

### Start Simulation (Admin)
```http
POST /simulator/start
```

**Request Body:**
```json
{
  "name": "Test Simulation",
  "description": "Testing outage scenarios",
  "target_divisions": ["ACC-01", "ASH-01"],
  "start_time": "2023-12-24T10:00:00Z",
  "duration_hours": 2.0,
  "report_frequency_minutes": 5.0,
  "num_simulated_users": 20,
  "outage_probability": 0.3,
  "noise_level": 0.1,
  "cluster_mode": false,
  "rolling_blackouts": false
}
```

### Stop Simulation (Admin)
```http
POST /simulator/{session_id}/stop
```

### Get Simulation Sessions (Admin)
```http
GET /simulator/sessions
```

### Delete Simulation Session (Admin)
```http
DELETE /simulator/{session_id}
```

### Reset All Simulator Data (Admin)
```http
POST /simulator/reset
```

## Maintenance API

### Create Maintenance Event (Admin)
```http
POST /maintenance
```

**Request Body:**
```json
{
  "division_id": "ACC-01",
  "title": "Scheduled Maintenance",
  "description": "Transformer replacement",
  "start_time": "2023-12-25T02:00:00Z",
  "end_time": "2023-12-25T06:00:00Z",
  "affected_areas": {"streets": ["Independence Ave", "Ring Road"]}
}
```

### Get Maintenance Events
```http
GET /maintenance
```

**Query Parameters:**
- `division_id` (optional)
- `active_only` (default: true)

### Update Maintenance Event (Admin)
```http
PUT /maintenance/{event_id}
```

### Delete Maintenance Event (Admin)
```http
DELETE /maintenance/{event_id}
```

## Admin API

### Get Admin Stats
```http
GET /admin/stats
```

**Response:**
```json
{
  "total_users": 1250,
  "total_reports": 15430,
  "total_divisions": 20,
  "active_simulations": 1,
  "alerts_sent_today": 45
}
```

### Moderate Report (Admin)
```http
POST /admin/reports/{report_id}/moderate
```

**Request Body:**
```json
{
  "action": "approve"
}
```

### Get Audit Log (Admin)
```http
GET /admin/audit-log
```

## WebSocket API

### Real-time Status Updates

Connect to: `ws://localhost:8000/ws/status`

**Message Format:**
```json
{
  "type": "status_update",
  "division_id": "ACC-01",
  "data": {
    "status": "off",
    "confidence": 0.8,
    "report_count": 12
  },
  "timestamp": "2023-12-24T10:00:00Z"
}
```

## Error Responses

All endpoints return standard HTTP status codes:

- `200` - Success
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `429` - Too Many Requests
- `500` - Internal Server Error

**Error Response Format:**
```json
{
  "detail": "Error message description"
}
```

## Rate Limiting

- Report submission: 10 requests per 5 minutes per user
- General API: No strict limits (configurable)

## Data Types

### Status Values
- `"on"` - Power available
- `"off"` - Power outage
- `"mixed"` - Inconsistent reports
- `"unknown"` - Insufficient data

### Source Types
- `"user"` - Real user report
- `"simulator"` - Generated test data
- `"admin"` - Administrative entry

### Alert Channels
- `"email"` - Email notifications
- `"sms"` - SMS notifications
- `"push"` - Push notifications