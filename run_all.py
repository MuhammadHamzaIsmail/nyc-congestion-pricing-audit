#!/usr/bin/env python3
"""
Master Run Script
Executes complete NYC Congestion Pricing Audit Pipeline
"""

import subprocess
import sys
import os
import time

def print_banner(text):
    """Print formatted banner"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70 + "\n")

def run_script(script_name, description):
    """Run a Python script and handle errors"""
    print_banner(description)
    
    try:
        result = subprocess.run(
            [sys.executable, script_name],
            check=True,
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if result.stderr:
            print("Warnings:", result.stderr)
        print(f"✓ {description} completed successfully!")
        return True
    
    except subprocess.CalledProcessError as e:
        print(f"✗ Error in {description}:")
        print(e.stdout)
        print(e.stderr)
        return False
    
    except Exception as e:
        print(f"✗ Unexpected error: {str(e)}")
        return False

def main():
    """Main execution pipeline"""
    
    print_banner("NYC CONGESTION PRICING AUDIT 2025 - MASTER PIPELINE")
    print("This script will execute the complete analysis pipeline:")
    print("  1. Data Ingestion & ETL")
    print("  2. Weather Analysis")
    print("  3. PDF Report Generation")
    print("  4. Dashboard Launch (optional)")
    print("\nEstimated time: 5-10 minutes (depending on data size)\n")
    
    # Check if we're in the right directory
    required_files = ['pipeline.py', 'weather_analysis.py', 'generate_report.py', 'dashboard.py']
    missing_files = [f for f in required_files if not os.path.exists(f)]
    
    if missing_files:
        print(f"✗ Error: Missing required files: {', '.join(missing_files)}")
        print("  Please run this script from the nyc_congestion_audit directory.")
        return
    
    # Ask for confirmation
    response = input("Ready to begin? (y/n): ").strip().lower()
    if response != 'y':
        print("Pipeline cancelled.")
        return
    
    start_time = time.time()
    
    # Step 1: Main Pipeline
    if not run_script('pipeline.py', 'STEP 1: Data Ingestion & Analysis'):
        print("\n⚠️  Pipeline failed. Check errors above.")
        print("Note: If data download fails, it may not be available yet on TLC website.")
        response = input("\nContinue anyway? (y/n): ").strip().lower()
        if response != 'y':
            return
    
    # Step 2: Weather Analysis
    if not run_script('weather_analysis.py', 'STEP 2: Weather & Rain Elasticity Analysis'):
        print("\n⚠️  Weather analysis failed. Report will be generated without weather data.")
        response = input("\nContinue to report generation? (y/n): ").strip().lower()
        if response != 'y':
            return
    
    # Step 3: Generate Report
    if not run_script('generate_report.py', 'STEP 3: PDF Report Generation'):
        print("\n⚠️  Report generation failed.")
    
    # Calculate elapsed time
    elapsed_time = time.time() - start_time
    minutes = int(elapsed_time // 60)
    seconds = int(elapsed_time % 60)
    
    print_banner("PIPELINE COMPLETE")
    print(f"Total execution time: {minutes}m {seconds}s\n")
    
    print("📁 Output files generated:")
    output_dir = "output"
    if os.path.exists(output_dir):
        for file in os.listdir(output_dir):
            filepath = os.path.join(output_dir, file)
            size = os.path.getsize(filepath) / 1024  # KB
            print(f"  ✓ {file} ({size:.1f} KB)")
    
    print("\n" + "="*70)
    print("  NEXT STEPS")
    print("="*70)
    print("\n1. View PDF Report:")
    print("   open output/audit_report.pdf")
    print("\n2. Launch Interactive Dashboard:")
    print("   streamlit run dashboard.py")
    print("\n3. Explore Raw Data:")
    print("   Check the output/ directory for JSON files")
    print("\n" + "="*70 + "\n")
    
    # Ask if user wants to launch dashboard
    response = input("Launch Streamlit dashboard now? (y/n): ").strip().lower()
    if response == 'y':
        print("\n🚀 Starting dashboard...")
        print("Dashboard will open in your browser automatically.")
        print("Press Ctrl+C to stop the dashboard server.\n")
        
        try:
            subprocess.run([sys.executable, '-m', 'streamlit', 'run', 'dashboard.py'])
        except KeyboardInterrupt:
            print("\n\n✓ Dashboard closed.")
        except Exception as e:
            print(f"\n✗ Error launching dashboard: {str(e)}")
            print("You can manually start it with: streamlit run dashboard.py")
    
    print("\n✅ All done! Thank you for using the NYC Congestion Pricing Audit system.\n")

if __name__ == "__main__":
    main()
