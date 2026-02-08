"""
Sample Data Generator
Creates synthetic taxi trip data for testing when real 2025 data is unavailable
"""

import pyarrow as pa
import pyarrow.parquet as pq
import numpy as np
from datetime import datetime, timedelta
import os
import random

DATA_DIR = "data"
CONGESTION_ZONE_IDS = [
    4, 12, 13, 24, 41, 42, 43, 45, 48, 50, 68, 74, 75, 79, 87, 88, 90, 100, 103, 104
]
ALL_ZONE_IDS = list(range(1, 264))

def generate_sample_month(year, month, num_trips=100000, taxi_type='yellow'):
    """Generate synthetic taxi data for one month"""
    
    print(f"Generating {num_trips:,} sample trips for {taxi_type} taxi {year}-{month:02d}...")
    
    # Date range for the month
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)
    
    days_in_month = (end_date - start_date).days
    
    # Generate random timestamps
    pickup_times = []
    for _ in range(num_trips):
        day_offset = random.randint(0, days_in_month - 1)
        hour = random.randint(0, 23)
        minute = random.randint(0, 59)
        second = random.randint(0, 59)
        
        pickup_time = start_date + timedelta(
            days=day_offset, 
            hours=hour, 
            minutes=minute, 
            seconds=second
        )
        pickup_times.append(pickup_time)
    
    # Generate trip durations (5-60 minutes)
    durations = np.random.exponential(15, num_trips) + 5
    durations = np.clip(durations, 5, 120)
    
    dropoff_times = [
        p + timedelta(minutes=d) 
        for p, d in zip(pickup_times, durations)
    ]
    
    # Generate locations (70% in congestion zone, 30% outside)
    pickup_locs = np.random.choice(
        ALL_ZONE_IDS, 
        size=num_trips,
        p=[0.7/len(CONGESTION_ZONE_IDS) if z in CONGESTION_ZONE_IDS else 0.3/(len(ALL_ZONE_IDS)-len(CONGESTION_ZONE_IDS)) 
           for z in ALL_ZONE_IDS]
    )
    
    dropoff_locs = np.random.choice(ALL_ZONE_IDS, size=num_trips)
    
    # Generate trip distances (0.5 - 20 miles)
    distances = np.random.exponential(2.5, num_trips) + 0.5
    distances = np.clip(distances, 0.1, 30)
    
    # Generate fares (based on distance and time)
    base_fare = 3.0
    per_mile = 2.5
    per_minute = 0.5
    
    fares = base_fare + (distances * per_mile) + (durations * per_minute)
    fares = np.clip(fares, 5, 200)
    
    # Generate tips (10-20% of fare for most trips)
    tip_rates = np.random.beta(2, 5, num_trips) * 0.3  # 0-30%
    tips = fares * tip_rates
    
    # Add congestion surcharge (only after Jan 5, 2025 for trips entering zone)
    congestion_surcharges = np.zeros(num_trips)
    
    if year >= 2025 and (month > 1 or (month == 1 and True)):  # After Jan 5
        for i in range(num_trips):
            # Trips entering congestion zone get surcharge
            if dropoff_locs[i] in CONGESTION_ZONE_IDS and pickup_locs[i] not in CONGESTION_ZONE_IDS:
                # 95% compliance rate
                if random.random() < 0.95:
                    congestion_surcharges[i] = 2.5  # Standard surcharge
    
    # Calculate total amounts
    total_amounts = fares + tips + congestion_surcharges + np.random.uniform(0, 2, num_trips)  # taxes/fees
    
    # Generate vendor IDs
    vendor_ids = np.random.choice([1, 2], size=num_trips, p=[0.6, 0.4])
    
    # Add some ghost trips (2% of data)
    ghost_indices = np.random.choice(num_trips, size=int(num_trips * 0.02), replace=False)
    
    for idx in ghost_indices:
        ghost_type = random.choice(['physics', 'teleporter', 'stationary'])
        
        if ghost_type == 'physics':
            # Impossible speed
            distances[idx] = 100  # 100 miles
            durations[idx] = 30   # 30 minutes = 200 MPH
        elif ghost_type == 'teleporter':
            # Very short time, high fare
            durations[idx] = 0.5
            fares[idx] = 50
            total_amounts[idx] = 60
        else:  # stationary
            # Zero distance but has fare
            distances[idx] = 0
            fares[idx] = random.uniform(10, 30)
            total_amounts[idx] = fares[idx] + 5
    
    # Create PyArrow table
    table = pa.table({
        'tpep_pickup_datetime' if taxi_type == 'yellow' else 'lpep_pickup_datetime': pickup_times,
        'tpep_dropoff_datetime' if taxi_type == 'yellow' else 'lpep_dropoff_datetime': dropoff_times,
        'PULocationID': pickup_locs,
        'DOLocationID': dropoff_locs,
        'trip_distance': distances,
        'fare_amount': fares,
        'tip_amount': tips,
        'total_amount': total_amounts,
        'congestion_surcharge': congestion_surcharges,
        'VendorID': vendor_ids
    })
    
    return table


def generate_year_data(year=2025, months=range(1, 13)):
    """Generate sample data for entire year"""
    
    os.makedirs(DATA_DIR, exist_ok=True)
    
    print(f"\n{'='*60}")
    print(f"Generating Sample Data for {year}")
    print(f"{'='*60}\n")
    
    for month in months:
        for taxi_type in ['yellow', 'green']:
            # Generate data
            num_trips = 100000 if taxi_type == 'yellow' else 50000
            table = generate_sample_month(year, month, num_trips, taxi_type)
            
            # Save to parquet
            filename = f"{taxi_type}_tripdata_{year}-{month:02d}.parquet"
            filepath = os.path.join(DATA_DIR, filename)
            
            pq.write_table(table, filepath, compression='snappy')
            
            print(f"  ✓ Saved {filename} ({len(table):,} rows)")
    
    print(f"\n{'='*60}")
    print(f"Sample data generation complete!")
    print(f"Generated {len(months) * 2} parquet files in {DATA_DIR}/")
    print(f"{'='*60}\n")


def main():
    """Main function"""
    print("\n" + "="*60)
    print("  NYC TAXI SAMPLE DATA GENERATOR")
    print("="*60)
    print("\nThis script generates synthetic taxi trip data for testing.")
    print("Use this when actual 2025 TLC data is not yet available.\n")
    
    response = input("Generate sample data for 2025? (y/n): ").strip().lower()
    
    if response == 'y':
        # Generate just Q1 for testing (can be extended)
        print("\nGenerating Q1 2025 data (Jan-Mar) + December for comparison...")
        generate_year_data(2025, months=[1, 2, 3, 12])
        
        print("\n✅ Sample data ready! You can now run:")
        print("   python pipeline.py")
    else:
        print("Cancelled.")


if __name__ == "__main__":
    main()
