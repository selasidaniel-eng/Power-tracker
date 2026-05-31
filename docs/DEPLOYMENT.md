# Deployment Guide

## Local Development

### Prerequisites
- Python 3.8+
- Node.js 16+
- PostgreSQL 12+ with PostGIS extension
- Redis (optional for development)

### Setup Steps

1. **Clone the repository**
```bash
git clone <repository-url>
cd ghana-power-tracker
```

2. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # Edit with your settings
```

3. **Database Setup**
```bash
# Create database
createdb power_tracker

# Enable PostGIS
psql power_tracker -c "CREATE EXTENSION postgis;"

# Initialize data
python -m database.init_db
```

4. **Frontend Setup**
```bash
cd ../frontend
npm install
```

5. **Start Services**
```bash
# Terminal 1: Backend
cd backend
uvicorn app:app --reload

# Terminal 2: Frontend
cd frontend
npm start
```

## Docker Deployment

### Quick Start with Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Or run in background
docker-compose up -d --build
```

### Manual Docker Build

```bash
# Backend
cd backend
docker build -t power-tracker-backend .
docker run -p 8000:8000 power-tracker-backend

# Frontend
cd frontend
docker build -t power-tracker-frontend .
docker run -p 3000:80 power-tracker-frontend
```

## Production Deployment

### 1. Infrastructure Requirements

- **Web Server:** Nginx or Apache
- **Application Server:** Gunicorn + Uvicorn workers
- **Database:** PostgreSQL with PostGIS
- **Cache:** Redis
- **SSL Certificate:** Let's Encrypt or commercial

### 2. Environment Configuration

Create production `.env` file:

```bash
DATABASE_URL=postgresql://user:password@db-host/power_tracker
REDIS_URL=redis://redis-host:6379
SECRET_KEY=your-production-secret-key
CORS_ORIGINS=https://yourdomain.com
```

### 3. Database Migration

```bash
# Run migrations (if using Alembic)
alembic upgrade head

# Or initialize with sample data
python -m database.init_db
```

### 4. Application Deployment

```bash
# Install production dependencies
pip install gunicorn

# Run with Gunicorn
gunicorn app:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### 5. Nginx Configuration

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    # SSL redirect
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    # SSL configuration
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    # Frontend
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Backend API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # WebSocket support
    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### 6. Process Management

Use systemd or supervisor for process management:

```ini
# /etc/supervisor/conf.d/power-tracker.conf
[program:power-tracker]
command=/path/to/venv/bin/gunicorn app:app -w 4 -k uvicorn.workers.UvicornWorker --bind 127.0.0.1:8000
directory=/path/to/app
user=www-data
autostart=true
autorestart=true
```

### 7. Monitoring

- **Application Logs:** Centralized logging (ELK stack)
- **Metrics:** Prometheus + Grafana
- **Health Checks:** `/health` endpoint
- **Database:** Connection pooling and monitoring

### 8. Backup Strategy

```bash
# Database backup
pg_dump power_tracker > backup.sql

# File backup (if any)
tar -czf files.tar.gz /path/to/uploads

# Automated backups with cron
0 2 * * * pg_dump power_tracker | gzip > /backups/db-$(date +\%Y\%m\%d).sql.gz
```

## Security Checklist

- [ ] Change default database passwords
- [ ] Use strong SECRET_KEY
- [ ] Enable SSL/TLS
- [ ] Configure firewall rules
- [ ] Set up fail2ban for SSH protection
- [ ] Regular security updates
- [ ] Database access restrictions
- [ ] API rate limiting
- [ ] Input validation and sanitization
- [ ] CORS properly configured
- [ ] Security headers enabled

## Scaling Considerations

### Horizontal Scaling
- Load balancer (nginx/haproxy)
- Multiple application servers
- Database read replicas
- Redis cluster

### Performance Optimization
- Database indexing
- Query optimization
- Caching strategy
- CDN for static assets
- Compression enabled

### Monitoring
- Application performance monitoring
- Database query monitoring
- Error tracking (Sentry)
- User analytics

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check PostgreSQL is running
   - Verify connection string
   - Check user permissions

2. **WebSocket Not Working**
   - Verify nginx proxy configuration
   - Check CORS settings
   - Confirm Redis connection

3. **Map Not Loading**
   - Check Leaflet CSS/JS loading
   - Verify API endpoints accessible
   - Check browser console for errors

### Logs Location
- Application: `/var/log/power-tracker/`
- Nginx: `/var/log/nginx/`
- PostgreSQL: `/var/log/postgresql/`

## Support

For deployment issues, check:
1. Application logs
2. Database connectivity
3. Network configuration
4. Resource usage (CPU, memory, disk)