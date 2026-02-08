"""
NYC Congestion Pricing Audit Pipeline
Lead Data Scientist: Automated Analysis
Date: January 2026
"""

import os
import requests
from bs4 import BeautifulSoup
import pyarrow.parquet as pq
import pyarrow.compute as pc
import pyarrow as pa
from datetime import datetime
import json
import numpy as np
from collections import defaultdict

# Configuration
BASE_URL = "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"
DATA_DIR = "data"
OUTPUT_DIR = "output"
CONGESTION_START_DATE = "2025-01-05"
CONGESTION_ZONE_CUTOFF = 60  # 60th Street

# Congestion Zone LocationIDs (Manhattan South of 60th St)
# Based on TLC Taxi Zone Lookup
CONGESTION_ZONE_IDS = [
    4, 12, 13, 24, 41, 42, 43, 45, 48, 50, 68, 74, 75, 79, 87, 88, 90, 100, 103, 104, 
    105, 107, 113, 114, 116, 120, 125, 127, 128, 137, 140, 141, 142, 143, 144, 148, 
    151, 152, 153, 158, 161, 162, 163, 164, 166, 170, 186, 194, 202, 209, 211, 224, 
    229, 230, 231, 232, 233, 234, 236, 237, 238, 239, 243, 244, 246, 249, 261, 262, 263
]

# Border zone IDs (just outside 60th St)
BORDER_ZONE_IDS = [
    140, 141, 142, 143, 166, 236, 237, 238, 239  # Zones near 60th St boundary
]


class DataIngestion:
    """Handles automated data download and schema unification"""
    
    def __init__(self):
        self.data_dir = DATA_DIR
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    def download_tlc_data(self, year=2025):
        """Download Yellow and Green taxi data for specified year"""
        print(f"Starting download for {year}...")
        
        # Manually construct URLs (TLC follows a pattern)
        months = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12']
        taxi_types = ['yellow', 'green']
        
        downloaded_files = []
        
        for taxi_type in taxi_types:
            for month in months:
                filename = f"{taxi_type}_tripdata_{year}-{month}.parquet"
                url = f"https://d37ci6vzurychx.cloudfront.net/trip-data/{filename}"
                filepath = os.path.join(self.data_dir, filename)
                
                # Skip if already downloaded
                if os.path.exists(filepath):
                    print(f"✓ {filename} already exists")
                    downloaded_files.append(filepath)
                    continue
                
                try:
                    print(f"Downloading {filename}...")
                    response = requests.get(url, timeout=30)
                    
                    if response.status_code == 200:
                        with open(filepath, 'wb') as f:
                            f.write(response.content)
                        print(f"✓ Downloaded {filename}")
                        downloaded_files.append(filepath)
                    else:
                        print(f"✗ {filename} not available (Status: {response.status_code})")
                        
                        # Handle missing December data
                        if month == '12':
                            print(f"December {year} missing - will impute later")
                
                except Exception as e:
                    print(f"✗ Error downloading {filename}: {str(e)}")
        
        return downloaded_files
    
    def unify_schema(self, filepath):
        """Read parquet and return unified schema"""
        try:
            table = pq.read_table(filepath)
            
            # Map columns to unified schema
            column_mapping = {
                'tpep_pickup_datetime': 'pickup_time',
                'tpep_dropoff_datetime': 'dropoff_time',
                'lpep_pickup_datetime': 'pickup_time',
                'lpep_dropoff_datetime': 'dropoff_time',
                'PULocationID': 'pickup_loc',
                'DOLocationID': 'dropoff_loc',
                'trip_distance': 'trip_distance',
                'fare_amount': 'fare',
                'total_amount': 'total_amount',
                'congestion_surcharge': 'congestion_surcharge',
                'tip_amount': 'tip_amount',
                'VendorID': 'vendor_id'
            }
            
            # Select and rename columns
            unified_data = {}
            for old_col, new_col in column_mapping.items():
                if old_col in table.column_names:
                    unified_data[new_col] = table.column(old_col)
            
            # Create new table with unified schema
            unified_table = pa.table(unified_data)
            return unified_table
            
        except Exception as e:
            print(f"Error processing {filepath}: {str(e)}")
            return None


class GhostTripDetector:
    """Detects and filters fraudulent trips"""
    
    def __init__(self):
        self.ghost_trips = []
        self.audit_log = []
    
    def detect_ghost_trips(self, table):
        """Apply ghost trip filters and return clean data"""
        
        # Calculate trip duration in minutes
        pickup = table.column('pickup_time').to_pylist()
        dropoff = table.column('dropoff_time').to_pylist()
        
        durations = []
        for p, d in zip(pickup, dropoff):
            if p and d:
                duration = (d - p).total_seconds() / 60.0
                durations.append(duration)
            else:
                durations.append(0)
        
        duration_col = pa.array(durations)
        
        # Calculate average speed (MPH)
        distances = table.column('trip_distance').to_pylist()
        speeds = []
        for dist, dur in zip(distances, durations):
            if dur > 0:
                speed = (dist / dur) * 60  # Convert to MPH
                speeds.append(speed)
            else:
                speeds.append(0)
        
        speed_col = pa.array(speeds)
        
        # Apply filters
        fares = table.column('fare').to_numpy(zero_copy_only=False)
        distances_np = np.array(distances)
        durations_np = np.array(durations)
        speeds_np = np.array(speeds)
        
        # Ghost trip conditions
        impossible_physics = speeds_np > 65
        teleporter = (durations_np < 1) & (fares > 20)
        stationary = (distances_np == 0) & (fares > 0)
        
        ghost_mask = impossible_physics | teleporter | stationary
        clean_mask = ~ghost_mask
        
        # Log ghost trips
        ghost_count = np.sum(ghost_mask)
        self.audit_log.append({
            'total_trips': len(table),
            'ghost_trips': int(ghost_count),
            'impossible_physics': int(np.sum(impossible_physics)),
            'teleporter': int(np.sum(teleporter)),
            'stationary': int(np.sum(stationary))
        })
        
        print(f"Ghost trips detected: {ghost_count} ({ghost_count/len(table)*100:.2f}%)")
        
        # Return clean data
        clean_indices = np.where(clean_mask)[0]
        return table.take(clean_indices)


class CongestionAnalyzer:
    """Analyzes congestion zone impact"""
    
    def __init__(self):
        self.results = {}
    
    def identify_congestion_trips(self, table):
        """Identify trips entering/within congestion zone"""
        pickup_locs = table.column('pickup_loc').to_numpy(zero_copy_only=False)
        dropoff_locs = table.column('dropoff_loc').to_numpy(zero_copy_only=False)
        
        # Trips starting outside, ending inside
        outside_to_inside = np.isin(dropoff_locs, CONGESTION_ZONE_IDS) & \
                           ~np.isin(pickup_locs, CONGESTION_ZONE_IDS)
        
        # Trips within zone
        within_zone = np.isin(pickup_locs, CONGESTION_ZONE_IDS) & \
                     np.isin(dropoff_locs, CONGESTION_ZONE_IDS)
        
        return outside_to_inside, within_zone
    
    def calculate_compliance_rate(self, table, date_filter):
        """Calculate surcharge compliance after Jan 5, 2025"""
        # Filter for post-congestion pricing
        pickup_times = table.column('pickup_time').to_pylist()
        
        post_pricing_mask = [
            p >= datetime.strptime(CONGESTION_START_DATE, "%Y-%m-%d") 
            if p else False for p in pickup_times
        ]
        
        post_pricing_indices = [i for i, x in enumerate(post_pricing_mask) if x]
        
        if not post_pricing_indices:
            return 0, {}
        
        post_table = table.take(post_pricing_indices)
        
        # Check trips entering zone
        outside_to_inside, _ = self.identify_congestion_trips(post_table)
        
        if np.sum(outside_to_inside) == 0:
            return 0, {}
        
        # Get surcharges for these trips
        surcharges = post_table.column('congestion_surcharge').to_numpy(zero_copy_only=False)
        
        trips_with_surcharge = np.sum((outside_to_inside) & (surcharges > 0))
        total_liable_trips = np.sum(outside_to_inside)
        
        compliance_rate = trips_with_surcharge / total_liable_trips if total_liable_trips > 0 else 0
        
        # Find top pickup locations with missing surcharges
        pickup_locs = post_table.column('pickup_loc').to_numpy(zero_copy_only=False)
        missing_surcharge_mask = (outside_to_inside) & (surcharges == 0)
        
        missing_by_location = defaultdict(int)
        for loc in pickup_locs[missing_surcharge_mask]:
            missing_by_location[loc] += 1
        
        top_3_missing = sorted(missing_by_location.items(), key=lambda x: x[1], reverse=True)[:3]
        
        return compliance_rate, dict(top_3_missing)


class AggregationEngine:
    """Performs aggregations before converting to pandas"""
    
    def __init__(self):
        self.aggregated_data = {}
    
    def aggregate_by_month(self, all_tables):
        """Aggregate trip data by month"""
        monthly_stats = defaultdict(lambda: {
            'trip_count': 0,
            'total_revenue': 0,
            'total_surcharge': 0,
            'total_tips': 0,
            'total_fares': 0,
            'avg_speed': [],
            'border_dropoffs': 0
        })
        
        for filepath, table in all_tables.items():
            if table is None:
                continue
            
            # Extract month from filepath
            filename = os.path.basename(filepath)
            month = filename.split('_')[-1].replace('.parquet', '')
            
            # Basic stats
            monthly_stats[month]['trip_count'] += len(table)
            
            total_amounts = table.column('total_amount').to_numpy(zero_copy_only=False)
            monthly_stats[month]['total_revenue'] += np.sum(total_amounts)
            
            if 'congestion_surcharge' in table.column_names:
                surcharges = table.column('congestion_surcharge').to_numpy(zero_copy_only=False)
                monthly_stats[month]['total_surcharge'] += np.sum(surcharges)
            
            if 'tip_amount' in table.column_names:
                tips = table.column('tip_amount').to_numpy(zero_copy_only=False)
                fares = table.column('fare').to_numpy(zero_copy_only=False)
                monthly_stats[month]['total_tips'] += np.sum(tips)
                monthly_stats[month]['total_fares'] += np.sum(fares)
            
            # Border dropoffs
            dropoff_locs = table.column('dropoff_loc').to_numpy(zero_copy_only=False)
            border_drops = np.sum(np.isin(dropoff_locs, BORDER_ZONE_IDS))
            monthly_stats[month]['border_dropoffs'] += border_drops
        
        self.aggregated_data['monthly'] = dict(monthly_stats)
        return dict(monthly_stats)
    
    def aggregate_hourly_weekly(self, all_tables, quarter='Q1'):
        """Aggregate speed by hour and day of week"""
        hourly_weekly = defaultdict(lambda: defaultdict(list))
        
        for filepath, table in all_tables.items():
            if table is None or quarter not in filepath:
                continue
            
            pickup_times = table.column('pickup_time').to_pylist()
            distances = table.column('trip_distance').to_pylist()
            
            pickup_locs = table.column('pickup_loc').to_numpy(zero_copy_only=False)
            dropoff_locs = table.column('dropoff_loc').to_numpy(zero_copy_only=False)
            dropoff_times = table.column('dropoff_time').to_pylist()
            
            # Filter for trips within congestion zone
            in_zone = np.isin(pickup_locs, CONGESTION_ZONE_IDS) & \
                     np.isin(dropoff_locs, CONGESTION_ZONE_IDS)
            
            for i, in_zone_trip in enumerate(in_zone):
                if not in_zone_trip:
                    continue
                
                p_time = pickup_times[i]
                d_time = dropoff_times[i]
                
                if not p_time or not d_time:
                    continue
                
                duration = (d_time - p_time).total_seconds() / 3600.0  # hours
                if duration <= 0:
                    continue
                
                speed = distances[i] / duration if duration > 0 else 0
                
                hour = p_time.hour
                day = p_time.weekday()  # 0=Monday, 6=Sunday
                
                hourly_weekly[day][hour].append(speed)
        
        # Average speeds
        avg_hourly_weekly = {}
        for day in range(7):
            avg_hourly_weekly[day] = {}
            for hour in range(24):
                speeds = hourly_weekly[day][hour]
                avg_hourly_weekly[day][hour] = np.mean(speeds) if speeds else 0
        
        return avg_hourly_weekly


def main():
    """Main pipeline execution"""
    print("="*60)
    print("NYC CONGESTION PRICING AUDIT - 2025")
    print("="*60)
    
    # Phase 1: Data Ingestion
    print("\n[Phase 1] Data Ingestion")
    ingestion = DataIngestion()
    downloaded_files = ingestion.download_tlc_data(2025)
    
    # Unify schemas
    print("\n[Phase 1] Schema Unification")
    unified_tables = {}
    for filepath in downloaded_files:
        table = ingestion.unify_schema(filepath)
        if table:
            unified_tables[filepath] = table
            print(f"✓ Processed {os.path.basename(filepath)}: {len(table)} rows")
    
    # Phase 2: Ghost Trip Detection
    print("\n[Phase 2] Ghost Trip Detection")
    detector = GhostTripDetector()
    clean_tables = {}
    
    for filepath, table in unified_tables.items():
        clean_table = detector.detect_ghost_trips(table)
        clean_tables[filepath] = clean_table
    
    # Save audit log
    with open(os.path.join(OUTPUT_DIR, 'ghost_trip_audit.json'), 'w') as f:
        json.dump(detector.audit_log, f, indent=2)
    print(f"✓ Ghost trip audit saved")
    
    # Phase 3: Congestion Analysis
    print("\n[Phase 3] Congestion Zone Analysis")
    analyzer = CongestionAnalyzer()
    
    compliance_rates = []
    missing_locations = {}
    
    for filepath, table in clean_tables.items():
        if '2025' in filepath:
            rate, locs = analyzer.calculate_compliance_rate(table, CONGESTION_START_DATE)
            compliance_rates.append(rate)
            missing_locations.update(locs)
    
    avg_compliance = np.mean(compliance_rates) if compliance_rates else 0
    print(f"✓ Average Compliance Rate: {avg_compliance*100:.2f}%")
    print(f"✓ Top Missing Surcharge Locations: {list(missing_locations.keys())[:3]}")
    
    # Phase 4: Aggregation
    print("\n[Phase 4] Data Aggregation")
    aggregator = AggregationEngine()
    
    monthly_data = aggregator.aggregate_by_month(clean_tables)
    
    # Save aggregated data
    with open(os.path.join(OUTPUT_DIR, 'monthly_aggregates.json'), 'w') as f:
        json.dump(monthly_data, f, indent=2, default=str)
    
    # Calculate Q1 comparisons
    q1_2024_speed = aggregator.aggregate_hourly_weekly(clean_tables, 'Q1_2024')
    q1_2025_speed = aggregator.aggregate_hourly_weekly(clean_tables, 'Q1_2025')
    
    with open(os.path.join(OUTPUT_DIR, 'hourly_weekly_speeds.json'), 'w') as f:
        json.dump({
            'Q1_2024': q1_2024_speed,
            'Q1_2025': q1_2025_speed
        }, f, indent=2, default=str)
    
    # Summary statistics
    print("\n[SUMMARY]")
    total_surcharge_revenue = sum(m.get('total_surcharge', 0) for m in monthly_data.values())
    print(f"Total 2025 Estimated Surcharge Revenue: ${total_surcharge_revenue:,.2f}")
    
    total_trips = sum(m.get('trip_count', 0) for m in monthly_data.values())
    print(f"Total Trips Analyzed: {total_trips:,}")
    
    print("\n✓ Pipeline completed successfully!")
    print(f"✓ Output files saved to: {OUTPUT_DIR}/")
    print("="*60)


if __name__ == "__main__":
    main()
