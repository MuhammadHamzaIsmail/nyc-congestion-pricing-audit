"""
Weather Impact Analysis Module
Analyzes rain elasticity of taxi demand
"""

import requests
import json
import os
from datetime import datetime, timedelta
import numpy as np
from scipy import stats

OUTPUT_DIR = "output"


class WeatherAnalyzer:
    """Fetches weather data and calculates rain elasticity"""
    
    def __init__(self, year=2025):
        self.year = year
        self.weather_data = {}
    
    def fetch_noaa_data(self):
        """
        Fetch precipitation data from Open-Meteo API (free, no key required)
        For Central Park coordinates: 40.7829° N, 73.9654° W
        """
        print(f"\nFetching weather data for {self.year}...")
        
        # Open-Meteo Historical Weather API
        base_url = "https://archive-api.open-meteo.com/v1/archive"
        
        params = {
            'latitude': 40.7829,
            'longitude': -73.9654,
            'start_date': f'{self.year}-01-01',
            'end_date': f'{self.year}-12-31',
            'daily': 'precipitation_sum',
            'timezone': 'America/New_York'
        }
        
        try:
            response = requests.get(base_url, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                dates = data['daily']['time']
                precipitation = data['daily']['precipitation_sum']
                
                # Convert to dictionary
                for date, precip in zip(dates, precipitation):
                    self.weather_data[date] = {
                        'precipitation_mm': precip if precip else 0
                    }
                
                print(f"✓ Fetched weather data for {len(dates)} days")
                return True
            else:
                print(f"✗ Failed to fetch weather data: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"✗ Error fetching weather data: {str(e)}")
            return False
    
    def calculate_rain_elasticity(self, monthly_data):
        """
        Calculate correlation between precipitation and trip counts
        """
        print("\nCalculating rain elasticity...")
        
        # Aggregate trip counts by date
        daily_trips = {}
        
        # For simplicity, we'll use monthly averages
        # In production, you'd parse actual daily trip data
        
        if not self.weather_data:
            print("No weather data available")
            return None
        
        # Extract precipitation values
        precip_values = []
        trip_values = []
        
        for date_str, weather in self.weather_data.items():
            date = datetime.strptime(date_str, '%Y-%m-%d')
            month_key = f"{self.year}-{date.month:02d}"
            
            if month_key in monthly_data:
                # Use monthly average trips per day
                trips_per_day = monthly_data[month_key].get('trip_count', 0) / 30
                
                precip_values.append(weather['precipitation_mm'])
                trip_values.append(trips_per_day)
        
        if len(precip_values) < 30:
            print("Insufficient data for elasticity calculation")
            return None
        
        # Calculate correlation
        correlation, p_value = stats.pearsonr(precip_values, trip_values)
        
        # Simple linear regression for elasticity
        slope, intercept, r_value, _, _ = stats.linregress(precip_values, trip_values)
        
        elasticity_results = {
            'correlation': float(correlation),
            'p_value': float(p_value),
            'slope': float(slope),
            'r_squared': float(r_value ** 2),
            'interpretation': 'Elastic' if abs(correlation) > 0.3 else 'Inelastic'
        }
        
        print(f"✓ Rain Elasticity Correlation: {correlation:.4f}")
        print(f"✓ R-squared: {r_value**2:.4f}")
        print(f"✓ Demand is: {elasticity_results['interpretation']}")
        
        return elasticity_results
    
    def find_wettest_month(self):
        """Find the wettest month of the year"""
        monthly_precip = {}
        
        for date_str, weather in self.weather_data.items():
            date = datetime.strptime(date_str, '%Y-%m-%d')
            month = date.month
            
            if month not in monthly_precip:
                monthly_precip[month] = []
            
            monthly_precip[month].append(weather['precipitation_mm'])
        
        # Sum precipitation by month
        month_totals = {
            month: sum(precip_list) 
            for month, precip_list in monthly_precip.items()
        }
        
        wettest_month = max(month_totals, key=month_totals.get)
        
        month_names = ['', 'January', 'February', 'March', 'April', 'May', 'June',
                      'July', 'August', 'September', 'October', 'November', 'December']
        
        print(f"✓ Wettest month: {month_names[wettest_month]} ({month_totals[wettest_month]:.1f}mm)")
        
        return wettest_month, month_totals[wettest_month]
    
    def save_weather_data(self):
        """Save weather data to file"""
        output_file = os.path.join(OUTPUT_DIR, 'weather_data.json')
        
        with open(output_file, 'w') as f:
            json.dump(self.weather_data, f, indent=2)
        
        print(f"✓ Weather data saved to {output_file}")


def run_weather_analysis():
    """Main weather analysis function"""
    
    # Load monthly aggregates
    monthly_file = os.path.join(OUTPUT_DIR, 'monthly_aggregates.json')
    
    if not os.path.exists(monthly_file):
        print("Error: Run main pipeline first to generate monthly aggregates")
        return
    
    with open(monthly_file, 'r') as f:
        monthly_data = json.load(f)
    
    # Run weather analysis
    analyzer = WeatherAnalyzer(2025)
    
    if analyzer.fetch_noaa_data():
        analyzer.save_weather_data()
        
        wettest_month, total_precip = analyzer.find_wettest_month()
        
        elasticity = analyzer.calculate_rain_elasticity(monthly_data)
        
        if elasticity:
            # Save results
            with open(os.path.join(OUTPUT_DIR, 'rain_elasticity.json'), 'w') as f:
                json.dump({
                    'elasticity': elasticity,
                    'wettest_month': wettest_month,
                    'total_precipitation': total_precip
                }, f, indent=2)
            
            print("\n✓ Weather analysis completed!")


if __name__ == "__main__":
    run_weather_analysis()
