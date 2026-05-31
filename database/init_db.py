"""
Database initialization script
Run this to set up the database with initial data
"""

import logging
import sys
import os

# Add the parent directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import init_db, get_db
from backend.models import ECGDivision

# Sample ECG divisions for Ghana
# These are representative divisions - in production, use actual ECG data
GHANA_DIVISIONS = [
    # Greater Accra Region
    {"id": "ACC-01", "name": "Accra Central", "region": "Greater Accra", "lat": 5.6037, "lng": -0.1870},
    {"id": "ACC-02", "name": "Tema", "region": "Greater Accra", "lat": 5.6698, "lng": -0.0166},
    {"id": "ACC-03", "name": "East Legon", "region": "Greater Accra", "lat": 5.6500, "lng": -0.1500},
    {"id": "ACC-04", "name": "Kaneshie", "region": "Greater Accra", "lat": 5.5833, "lng": -0.2333},

    # Ashanti Region
    {"id": "ASH-01", "name": "Kumasi Central", "region": "Ashanti", "lat": 6.6666, "lng": -1.6163},
    {"id": "ASH-02", "name": "Obuasi", "region": "Ashanti", "lat": 6.2000, "lng": -1.6833},
    {"id": "ASH-03", "name": "Ejisu", "region": "Ashanti", "lat": 6.7167, "lng": -1.4333},

    # Western Region
    {"id": "WES-01", "name": "Takoradi", "region": "Western", "lat": 4.9123, "lng": -1.7744},
    {"id": "WES-02", "name": "Sekondi", "region": "Western", "lat": 4.9333, "lng": -1.7167},

    # Eastern Region
    {"id": "EAS-01", "name": "Koforidua", "region": "Eastern", "lat": 6.0833, "lng": -0.2500},
    {"id": "EAS-02", "name": "Nkawkaw", "region": "Eastern", "lat": 6.5500, "lng": -0.7667},

    # Central Region
    {"id": "CEN-01", "name": "Cape Coast", "region": "Central", "lat": 5.1053, "lng": -1.2466},
    {"id": "CEN-02", "name": "Winneba", "region": "Central", "lat": 5.3333, "lng": -0.6167},

    # Northern Region
    {"id": "NOR-01", "name": "Tamale", "region": "Northern", "lat": 9.4075, "lng": -0.8533},
    {"id": "NOR-02", "name": "Yendi", "region": "Northern", "lat": 9.4333, "lng": -0.0167},

    # Upper East Region
    {"id": "UEA-01", "name": "Bolgatanga", "region": "Upper East", "lat": 10.7833, "lng": -0.8500},

    # Upper West Region
    {"id": "UWE-01", "name": "Wa", "region": "Upper West", "lat": 10.0667, "lng": -2.5000},

    # Volta Region
    {"id": "VOL-01", "name": "Ho", "region": "Volta", "lat": 6.6000, "lng": 0.4667},
    {"id": "VOL-02", "name": "Keta", "region": "Volta", "lat": 5.9167, "lng": 0.9833},
]

def create_initial_divisions():
    """Create initial ECG divisions"""

    logging.info("Creating initial ECG divisions...")

    db = next(get_db())
    try:
        for division_data in GHANA_DIVISIONS:
            # Check if division already exists
            existing = db.query(ECGDivision).filter(ECGDivision.id == division_data["id"]).first()
            if existing:
                continue

            division = ECGDivision(
                id=division_data["id"],
                name=division_data["name"],
                region=division_data["region"],
                center_lat=division_data["lat"],
                center_lng=division_data["lng"],
                population_estimate=50000  # Placeholder
            )

            db.add(division)
            logging.info(f"Created division: {division_data['id']} - {division_data['name']}")

        db.commit()
    finally:
        db.close()

    logging.info("Initial divisions created successfully")

def main():
    """Main initialization function"""

    logging.basicConfig(level=logging.INFO)

    # Initialize database
    init_db()

    # Create initial divisions
    create_initial_divisions()

    logging.info("Database initialization complete!")

if __name__ == "__main__":
    main()