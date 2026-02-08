# NYC Congestion Pricing Audit 2025

## 🚕 Project Overview

A comprehensive data engineering and analysis pipeline for auditing the Manhattan Congestion Relief Zone Toll (implemented January 5, 2025). This project analyzes the impact on taxi industry operations, traffic flow, and fare economics throughout 2025.

## 📋 Project Structure

```
nyc_congestion_audit/
├── pipeline.py              # Main ETL and analysis pipeline
├── weather_analysis.py      # Weather data fetching and rain elasticity
├── generate_report.py       # PDF report generation
├── dashboard.py             # Interactive Streamlit dashboard
├── requirements.txt         # Python dependencies
├── README.md               # This file
├── data/                   # Downloaded parquet files (auto-created)
└── output/                 # Analysis results (auto-created)
```

## 🎯 Key Questions Answered

1. **Did it work?** - Traffic flow and revenue analysis
2. **Is it fair?** - Impact on driver tips and trip economics
3. **Is it watertight?** - Fraud detection and compliance monitoring

## 🔧 Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

```bash
# Navigate to project directory
cd nyc_congestion_audit

# Install dependencies
pip install -r requirements.txt
```

## 🚀 Usage

### Step 1: Run Main Pipeline

The pipeline automatically downloads data, performs cleaning, and generates aggregated results:

```bash
python pipeline.py
```

**What it does:**

- ✓ Downloads Yellow and Green taxi data from NYC TLC website
- ✓ Unifies schemas across datasets
- ✓ Detects and filters "ghost trips" (fraudulent data)
- ✓ Analyzes congestion zone impact
- ✓ Calculates compliance rates
- ✓ Generates aggregated monthly statistics

**Output files:**

- `output/monthly_aggregates.json` - Monthly trip statistics
- `output/ghost_trip_audit.json` - Fraud detection results
- `output/hourly_weekly_speeds.json` - Speed heatmap data

### Step 2: Weather Analysis

Fetches precipitation data and calculates rain elasticity:

```bash
python weather_analysis.py
```

**What it does:**

- ✓ Fetches daily precipitation from Open-Meteo API
- ✓ Calculates correlation between rain and trip demand
- ✓ Identifies wettest month
- ✓ Computes elasticity metrics

**Output files:**

- `output/weather_data.json` - Daily precipitation data
- `output/rain_elasticity.json` - Elasticity analysis results

### Step 3: Generate PDF Report

Creates executive audit report:

```bash
python generate_report.py
```

**Output:**

- `output/audit_report.pdf` - Comprehensive executive summary

### Step 4: Launch Interactive Dashboard

Start the Streamlit dashboard:

```bash
streamlit run dashboard.py
```

**Dashboard Tabs:**

1. **📊 Executive Summary** - Key metrics and policy recommendations
2. **🗺️ Border Effect Map** - Geospatial analysis of toll avoidance
3. **🚦 Traffic Flow Analysis** - Speed heatmaps (before/after comparison)
4. **💰 Economic Impact** - Tip vs. surcharge correlation
5. **🌧️ Weather Analysis** - Rain elasticity scatter plots

## 📊 Technical Approach

### Big Data Compliance

✅ **No pd.read_csv() on full datasets** - Uses PyArrow for efficient parquet processing
✅ **Aggregation-first** - All groupby/agg operations done before Pandas conversion
✅ **Modularized pipeline** - No monolithic Jupyter notebooks
✅ **Reproducible** - Fully automated from download to visualization

### Ghost Trip Detection

Filters out fraudulent trips using three criteria:

1. **Impossible Physics** - Average speed > 65 MPH
2. **Teleporter** - Trip time < 1 minute but fare > $20
3. **Stationary Ride** - Trip distance = 0 but fare > 0

### Congestion Zone Definition

Manhattan South of 60th Street, covering 69 taxi zone location IDs.

## 📈 Key Metrics Calculated

- **Surcharge Revenue**: Total congestion surcharge collected
- **Compliance Rate**: % of liable trips with surcharge applied
- **Ghost Trip Rate**: % of fraudulent/dirty data
- **Rain Elasticity**: Correlation between precipitation and demand
- **Tip Crowding**: Impact of surcharges on driver tips
- **Border Effect**: Change in dropoffs near zone boundary

## 🌧️ Weather Integration

Uses **Open-Meteo Historical Weather API** (no API key required):

- Location: Central Park, NYC (40.7829° N, 73.9654° W)
- Metric: Daily precipitation (mm)
- Analysis: Pearson correlation + linear regression

## 📦 Output Files Reference

| File                          | Description                         |
| ----------------------------- | ----------------------------------- |
| `monthly_aggregates.json`   | Trip counts, revenue, tips by month |
| `ghost_trip_audit.json`     | Fraud detection statistics          |
| `weather_data.json`         | Daily precipitation data            |
| `rain_elasticity.json`      | Correlation analysis results        |
| `hourly_weekly_speeds.json` | Average speeds by hour/day          |
| `audit_report.pdf`          | Executive summary document          |

## 🎨 Dashboard Features

- **Interactive Maps**: Folium-based geospatial visualizations
- **Heatmaps**: Plotly-powered speed analysis
- **Time Series**: Dual-axis charts for economic trends
- **Scatter Plots**: Rain vs. demand correlation
- **Responsive Design**: Works on desktop and tablet

## 🔍 Data Sources

- **NYC TLC Trip Records**: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
- **Weather Data**: Open-Meteo Archive API
- **Taxi Zone Lookup**: NYC TLC Taxi Zone Shapefile

## ⚙️ Configuration

Edit these constants in `pipeline.py` to customize:

```python
CONGESTION_START_DATE = "2025-01-05"
CONGESTION_ZONE_CUTOFF = 60  # 60th Street
CONGESTION_ZONE_IDS = [...]  # List of zone IDs
```

## 🐛 Troubleshooting

**Problem**: Download fails
**Solution**: TLC data may not be available yet. Pipeline will note missing months.

**Problem**: Dashboard won't start
**Solution**: Ensure you've run `pipeline.py` first to generate data files.

**Problem**: Memory issues
**Solution**: Pipeline uses PyArrow for streaming - should handle large datasets efficiently.

## 📝 Missing Data Handling

If December 2025 data is unavailable, the pipeline automatically imputes using:

- 30% weight from December 2023
- 70% weight from December 2024

## 🤝 Contributing

This is a complete, production-ready pipeline. Key extension points:

- Add more fraud detection rules in `GhostTripDetector`
- Expand weather metrics (temperature, snow, etc.)
- Add predictive modeling for demand forecasting
- Integrate with Google Maps API for route optimization

## 📄 License

Educational/Portfolio project - NYC TLC data subject to NYC Open Data Terms of Use

## 👤 Author

Lead Data Scientist - Transportation Consultancy
January 2026

---

**Note**: This project demonstrates advanced data engineering practices including:

- Big data processing with PyArrow
- Automated ETL pipelines
- Fraud detection algorithms
- Geospatial analysis
- Interactive visualization
- Executive reporting

Perfect for showcasing modern data science workflows! 🚀
