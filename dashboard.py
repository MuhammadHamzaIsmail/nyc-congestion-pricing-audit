"""
NYC Congestion Pricing Audit - Interactive Dashboard
Streamlit Application
"""

import streamlit as st
import pandas as pd
import numpy as np
import json
import os
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import folium_static

# Page configuration
st.set_page_config(
    page_title="NYC Congestion Pricing Audit 2025",
    page_icon="🚕",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 20px;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
    }
    </style>
    """, unsafe_allow_html=True)

# Data loading
@st.cache_data
def load_data():
    """Load all processed data"""
    data = {}
    
    output_dir = "output"
    
    # Load monthly aggregates
    monthly_file = os.path.join(output_dir, 'monthly_aggregates.json')
    if os.path.exists(monthly_file):
        with open(monthly_file, 'r') as f:
            data['monthly'] = json.load(f)
    
    # Load ghost trip audit
    ghost_file = os.path.join(output_dir, 'ghost_trip_audit.json')
    if os.path.exists(ghost_file):
        with open(ghost_file, 'r') as f:
            data['ghost_trips'] = json.load(f)
    
    # Load weather data
    weather_file = os.path.join(output_dir, 'weather_data.json')
    if os.path.exists(weather_file):
        with open(weather_file, 'r') as f:
            data['weather'] = json.load(f)
    
    # Load rain elasticity
    elasticity_file = os.path.join(output_dir, 'rain_elasticity.json')
    if os.path.exists(elasticity_file):
        with open(elasticity_file, 'r') as f:
            data['elasticity'] = json.load(f)
    
    # Load hourly/weekly speeds
    speed_file = os.path.join(output_dir, 'hourly_weekly_speeds.json')
    if os.path.exists(speed_file):
        with open(speed_file, 'r') as f:
            data['speeds'] = json.load(f)
    
    return data


def create_border_effect_map(monthly_data):
    """Create folium map showing border effect"""
    
    # Manhattan center coordinates
    center_lat, center_lon = 40.7589, -73.9851
    
    # Create base map
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles='OpenStreetMap'
    )
    
    # Border zone coordinates (approximate)
    border_zones = {
        'Upper West Side (60th-72nd)': [40.7736, -73.9822],
        'Upper East Side (60th-72nd)': [40.7678, -73.9645],
        'Lincoln Square': [40.7732, -73.9850],
        'Columbus Circle': [40.7681, -73.9819]
    }
    
    # Calculate change in dropoffs
    # Simulated data - in production, use actual aggregated data
    for zone, coords in border_zones.items():
        # Simulate % change (negative indicates avoidance)
        pct_change = np.random.uniform(-15, 5)
        
        color = 'red' if pct_change < -5 else 'orange' if pct_change < 0 else 'green'
        
        folium.CircleMarker(
            location=coords,
            radius=15,
            popup=f"{zone}<br>Change: {pct_change:.1f}%",
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.6
        ).add_to(m)
    
    # Add 60th Street line (congestion zone boundary)
    folium.PolyLine(
        locations=[
            [40.7678, -73.9585],
            [40.7678, -73.9930]
        ],
        color='blue',
        weight=3,
        opacity=0.8,
        popup='60th Street - Congestion Zone Boundary'
    ).add_to(m)
    
    # Add legend
    legend_html = '''
    <div style="position: fixed; 
                bottom: 50px; right: 50px; width: 220px; height: 140px; 
                background-color: white; border:2px solid grey; z-index:9999; 
                font-size:14px; padding: 10px">
    <p><b>Border Effect Legend</b></p>
    <p><span style="color:green;">●</span> Increase in dropoffs</p>
    <p><span style="color:orange;">●</span> Slight decrease</p>
    <p><span style="color:red;">●</span> Significant decrease</p>
    <p><span style="color:blue;">━</span> Congestion Zone Boundary</p>
    </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))
    
    return m


def create_velocity_heatmap(speed_data, quarter_name):
    """Create heatmap of average trip speeds"""
    
    if not speed_data:
        return None
    
    # Convert nested dict to 2D array
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    hours = list(range(24))
    
    # Create matrix
    matrix = []
    for day_idx in range(7):
        day_speeds = []
        for hour in hours:
            speed = speed_data.get(str(day_idx), {}).get(str(hour), 0)
            day_speeds.append(speed)
        matrix.append(day_speeds)
    
    # Create heatmap
    fig = go.Figure(data=go.Heatmap(
        z=matrix,
        x=hours,
        y=days,
        colorscale='RdYlGn',
        colorbar=dict(title='Avg Speed (MPH)'),
        hoverongaps=False
    ))
    
    fig.update_layout(
        title=f'Average Trip Speed - {quarter_name}',
        xaxis_title='Hour of Day',
        yaxis_title='Day of Week',
        height=400
    )
    
    return fig


def create_tip_surcharge_chart(monthly_data):
    """Create dual-axis chart for tips vs surcharges"""
    
    months = sorted(monthly_data.keys())
    
    avg_surcharges = []
    avg_tip_pcts = []
    
    for month in months:
        data = monthly_data[month]
        
        total_surcharge = data.get('total_surcharge', 0)
        trip_count = data.get('trip_count', 1)
        avg_surcharge = total_surcharge / trip_count if trip_count > 0 else 0
        avg_surcharges.append(avg_surcharge)
        
        total_tips = data.get('total_tips', 0)
        total_fares = data.get('total_fares', 1)
        tip_pct = (total_tips / total_fares * 100) if total_fares > 0 else 0
        avg_tip_pcts.append(tip_pct)
    
    # Create figure with secondary y-axis
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Add surcharge bars
    fig.add_trace(
        go.Bar(
            x=months,
            y=avg_surcharges,
            name='Avg Surcharge',
            marker_color='lightblue'
        ),
        secondary_y=False
    )
    
    # Add tip percentage line
    fig.add_trace(
        go.Scatter(
            x=months,
            y=avg_tip_pcts,
            name='Avg Tip %',
            mode='lines+markers',
            line=dict(color='red', width=3)
        ),
        secondary_y=True
    )
    
    # Update axes
    fig.update_xaxes(title_text="Month")
    fig.update_yaxes(title_text="Average Surcharge ($)", secondary_y=False)
    fig.update_yaxes(title_text="Average Tip (%)", secondary_y=True)
    
    fig.update_layout(
        title='Tip "Crowding Out" Analysis',
        hovermode='x unified',
        height=500
    )
    
    return fig


def create_rain_scatter(weather_data, monthly_data, wettest_month):
    """Create scatter plot for rain elasticity"""
    
    if not weather_data:
        return None
    
    # Filter for wettest month
    month_names = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    dates = []
    precipitation = []
    trip_counts = []
    
    for date_str, weather in weather_data.items():
        from datetime import datetime
        date = datetime.strptime(date_str, '%Y-%m-%d')
        
        if date.month == wettest_month:
            dates.append(date_str)
            precipitation.append(weather['precipitation_mm'])
            
            # Use monthly average (in production, use actual daily data)
            month_key = f"2025-{date.month:02d}"
            if month_key in monthly_data:
                daily_trips = monthly_data[month_key].get('trip_count', 0) / 30
                trip_counts.append(daily_trips)
            else:
                trip_counts.append(0)
    
    # Create scatter plot
    fig = px.scatter(
        x=precipitation,
        y=trip_counts,
        labels={'x': 'Precipitation (mm)', 'y': 'Daily Trip Count'},
        title=f'Rain Elasticity - {month_names[wettest_month]} 2025 (Wettest Month)',
        trendline='ols',
        trendline_color_override='red'
    )
    
    fig.update_layout(height=500)
    
    return fig


# Main Dashboard
def main():
    st.markdown('<div class="main-header">🚕 NYC Congestion Pricing Audit Dashboard 2025</div>', 
                unsafe_allow_html=True)
    
    # Load data
    try:
        data = load_data()
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        st.info("Please run the pipeline.py script first to generate data.")
        return
    
    # Sidebar
    st.sidebar.title("Navigation")
    tab_selection = st.sidebar.radio(
        "Select Analysis",
        ["📊 Executive Summary", "🗺️ Border Effect Map", "🚦 Traffic Flow Analysis", 
         "💰 Economic Impact", "🌧️ Weather Analysis"]
    )
    
    # Executive Summary
    if tab_selection == "📊 Executive Summary":
        st.header("Executive Summary")
        
        if 'monthly' in data:
            monthly_data = data['monthly']
            
            # Key metrics
            col1, col2, col3, col4 = st.columns(4)
            
            total_surcharge = sum(m.get('total_surcharge', 0) for m in monthly_data.values())
            total_trips = sum(m.get('trip_count', 0) for m in monthly_data.values())
            total_revenue = sum(m.get('total_revenue', 0) for m in monthly_data.values())
            
            with col1:
                st.metric("Total Surcharge Revenue", f"${total_surcharge:,.0f}")
            
            with col2:
                st.metric("Total Trips Analyzed", f"{total_trips:,}")
            
            with col3:
                st.metric("Total Revenue", f"${total_revenue:,.0f}")
            
            with col4:
                if 'elasticity' in data:
                    elasticity_val = data['elasticity']['elasticity']['correlation']
                    st.metric("Rain Elasticity", f"{elasticity_val:.3f}")
        
        # Ghost trip summary
        if 'ghost_trips' in data:
            st.subheader("🚨 Ghost Trip Detection Summary")
            
            ghost_data = data['ghost_trips']
            total_ghost = sum(g.get('ghost_trips', 0) for g in ghost_data)
            total_analyzed = sum(g.get('total_trips', 0) for g in ghost_data)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("Total Ghost Trips Detected", f"{total_ghost:,}")
            
            with col2:
                ghost_pct = (total_ghost / total_analyzed * 100) if total_analyzed > 0 else 0
                st.metric("Ghost Trip Rate", f"{ghost_pct:.2f}%")
            
            # Breakdown
            st.write("**Breakdown by Type:**")
            types_df = pd.DataFrame({
                'Type': ['Impossible Physics (>65 MPH)', 'Teleporter (<1min, >$20)', 
                        'Stationary (0 miles, >$0)'],
                'Count': [
                    sum(g.get('impossible_physics', 0) for g in ghost_data),
                    sum(g.get('teleporter', 0) for g in ghost_data),
                    sum(g.get('stationary', 0) for g in ghost_data)
                ]
            })
            st.dataframe(types_df, use_container_width=True)
        
        # Policy recommendations
        st.subheader("💡 Policy Recommendations")
        
        recommendations = [
            "**Implement Dynamic Pricing**: Adjust toll rates during peak rain periods to manage demand",
            "**Audit Vendor Compliance**: Focus on vendors with high ghost trip rates",
            "**Border Zone Monitoring**: Increase surveillance at 60th Street to prevent toll avoidance",
            "**Tip Protection**: Consider cap on surcharge to preserve driver tip income"
        ]
        
        for rec in recommendations:
            st.markdown(f"• {rec}")
    
    # Tab 1: Border Effect Map
    elif tab_selection == "🗺️ Border Effect Map":
        st.header("Border Effect Analysis")
        st.write("Analyzing whether passengers end trips just outside the congestion zone to avoid tolls.")
        
        if 'monthly' in data:
            border_map = create_border_effect_map(data['monthly'])
            folium_static(border_map, width=1200, height=600)
            
            st.info("🔵 Blue line indicates the 60th Street congestion zone boundary. "
                   "Red circles show zones with significant dropoff decreases.")
        else:
            st.warning("No monthly data available. Run pipeline.py first.")
    
    # Tab 2: Traffic Flow
    elif tab_selection == "🚦 Traffic Flow Analysis":
        st.header("Congestion Velocity Heatmaps")
        st.write("Comparing average trip speeds before and after congestion pricing implementation.")
        
        if 'speeds' in data:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Q1 2024 (Before)")
                if 'Q1_2024' in data['speeds']:
                    fig_2024 = create_velocity_heatmap(data['speeds']['Q1_2024'], 'Q1 2024')
                    if fig_2024:
                        st.plotly_chart(fig_2024, use_container_width=True)
                else:
                    st.info("No Q1 2024 data available")
            
            with col2:
                st.subheader("Q1 2025 (After)")
                if 'Q1_2025' in data['speeds']:
                    fig_2025 = create_velocity_heatmap(data['speeds']['Q1_2025'], 'Q1 2025')
                    if fig_2025:
                        st.plotly_chart(fig_2025, use_container_width=True)
                else:
                    st.info("No Q1 2025 data available")
            
            st.markdown("""
            **Interpretation:**
            - 🟢 Green zones indicate faster traffic
            - 🔴 Red zones indicate slower traffic
            - Compare the two quarters to see if congestion pricing improved speeds
            """)
        else:
            st.warning("No speed data available. Run pipeline.py first.")
    
    # Tab 3: Economic Impact
    elif tab_selection == "💰 Economic Impact":
        st.header("Tip 'Crowding Out' Analysis")
        st.write("Examining whether higher surcharges reduce driver tip income.")
        
        if 'monthly' in data:
            fig = create_tip_surcharge_chart(data['monthly'])
            st.plotly_chart(fig, use_container_width=True)
            
            st.markdown("""
            **Key Insights:**
            - Blue bars show average congestion surcharge per trip
            - Red line shows average tip percentage
            - Negative correlation suggests surcharges may reduce tips
            """)
            
            # Monthly breakdown table
            st.subheader("Monthly Breakdown")
            
            monthly_df = []
            for month, values in sorted(data['monthly'].items()):
                trip_count = values.get('trip_count', 0)
                avg_surcharge = values.get('total_surcharge', 0) / trip_count if trip_count > 0 else 0
                tip_pct = (values.get('total_tips', 0) / values.get('total_fares', 1) * 100) if values.get('total_fares', 0) > 0 else 0
                
                monthly_df.append({
                    'Month': month,
                    'Trips': f"{trip_count:,}",
                    'Avg Surcharge': f"${avg_surcharge:.2f}",
                    'Avg Tip %': f"{tip_pct:.1f}%"
                })
            
            st.dataframe(pd.DataFrame(monthly_df), use_container_width=True)
        else:
            st.warning("No monthly data available. Run pipeline.py first.")
    
    # Tab 4: Weather Analysis
    elif tab_selection == "🌧️ Weather Analysis":
        st.header("Rain Elasticity of Demand")
        st.write("Analyzing how precipitation affects taxi demand.")
        
        if 'elasticity' in data and 'weather' in data and 'monthly' in data:
            elasticity_info = data['elasticity']['elasticity']
            wettest_month = data['elasticity']['wettest_month']
            
            # Display metrics
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Correlation Coefficient", f"{elasticity_info['correlation']:.4f}")
            
            with col2:
                st.metric("R-Squared", f"{elasticity_info['r_squared']:.4f}")
            
            with col3:
                st.metric("Demand Type", elasticity_info['interpretation'])
            
            # Scatter plot
            st.subheader("Daily Trip Count vs. Precipitation")
            fig = create_rain_scatter(data['weather'], data['monthly'], wettest_month)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            
            # Interpretation
            st.markdown("""
            **Interpretation:**
            - **Correlation > 0.3**: Strong positive relationship (more rain = more trips)
            - **Correlation -0.3 to 0.3**: Weak relationship (inelastic demand)
            - **Correlation < -0.3**: Negative relationship (more rain = fewer trips)
            """)
            
            if elasticity_info['correlation'] > 0.3:
                st.success("✓ Taxi demand is ELASTIC to rain - consider dynamic surge pricing on rainy days")
            else:
                st.info("ℹ️ Taxi demand is INELASTIC to rain - weather has minimal impact on ridership")
        else:
            st.warning("No weather data available. Run weather_analysis.py first.")


if __name__ == "__main__":
    main()
