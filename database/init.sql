-- Database initialization script for Docker
-- This will be run when the PostgreSQL container starts

-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Create the database and user (already done via environment variables)
-- But let's ensure the user has proper permissions
GRANT ALL PRIVILEGES ON DATABASE power_tracker TO power_user;