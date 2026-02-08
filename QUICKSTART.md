# 🚀 QUICK START GUIDE

## NYC Congestion Pricing Audit 2025

### ⚡ 60-Second Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run everything!
python run_all.py
```

That's it! The script will:
- ✓ Download NYC taxi data
- ✓ Detect fraudulent trips
- ✓ Analyze congestion impact
- ✓ Fetch weather data
- ✓ Generate PDF report
- ✓ Launch interactive dashboard

---

## 📖 Manual Execution (Step-by-Step)

If you prefer to run components individually:

### Step 1: Main Pipeline
```bash
python pipeline.py
```
**Output**: `output/monthly_aggregates.json`, `output/ghost_trip_audit.json`

### Step 2: Weather Analysis
```bash
python weather_analysis.py
```
**Output**: `output/weather_data.json`, `output/rain_elasticity.json`

### Step 3: Generate Report
```bash
python generate_report.py
```
**Output**: `output/audit_report.pdf`

### Step 4: View Dashboard
```bash
streamlit run dashboard.py
```
**Opens**: Interactive web dashboard in your browser

---

## 📊 What You Get

### 1. PDF Executive Report
- Total surcharge revenue
- Rain elasticity score
- Top suspicious vendors
- Policy recommendations

**Location**: `output/audit_report.pdf`

### 2. Interactive Dashboard
5 tabs with visualizations:
- 📊 Executive Summary
- 🗺️ Border Effect Map
- 🚦 Traffic Flow Heatmaps
- 💰 Economic Impact Charts
- 🌧️ Weather Analysis

**Access**: `streamlit run dashboard.py`

### 3. Raw Data Files (JSON)
All aggregated results for custom analysis

**Location**: `output/` directory

---

## 🎯 Key Features

✅ **Big Data Compliant** - Uses PyArrow (no pd.read_csv on full datasets)  
✅ **Fraud Detection** - Identifies 3 types of ghost trips  
✅ **Weather Integration** - Free Open-Meteo API (no key needed)  
✅ **Geospatial Analysis** - Interactive Folium maps  
✅ **Production Ready** - Fully modular, reproducible pipeline  

---

## ⏱️ Expected Runtime

| Component | Time | Data Size |
|-----------|------|-----------|
| Data Download | 2-5 min | ~500MB-2GB |
| Processing | 1-3 min | Depends on records |
| Weather API | 10-30 sec | 365 days |
| Report Gen | 5-10 sec | PDF creation |
| **TOTAL** | **5-10 min** | |

---

## 🆘 Troubleshooting

**Problem**: Import errors  
**Fix**: `pip install -r requirements.txt`

**Problem**: No data downloaded  
**Fix**: TLC data may not be published yet - check [NYC TLC website](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

**Problem**: Dashboard won't start  
**Fix**: Run `pipeline.py` first to generate data files

**Problem**: Weather API fails  
**Fix**: Check internet connection - API requires no authentication

---

## 💡 Pro Tips

1. **First Run**: Use `python run_all.py` for complete automation
2. **Subsequent Runs**: Data is cached in `data/` folder (won't re-download)
3. **Customization**: Edit constants in `pipeline.py` (zone IDs, dates, etc.)
4. **Export Data**: All JSON files can be imported into other tools

---

## 📞 Need Help?

Check the full `README.md` for:
- Detailed technical documentation
- Architecture overview
- Configuration options
- Extension points

---

**Ready to analyze NYC's congestion pricing? Let's go! 🚕💨**
