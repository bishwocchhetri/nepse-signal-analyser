"""
Helper script to run the API with various options.
"""

import uvicorn
import sys
import os

if __name__ == "__main__":
    # Check if data directory exists
    if not os.path.exists("data"):
        print("⚠️  Warning: 'data' directory not found!")
        print("Please create a 'data' directory and add your CSV files.")
        print("Continuing anyway...")
    
    # Count CSV files
    csv_files = []
    if os.path.exists("data"):
        csv_files = [f for f in os.listdir("data") if f.endswith('.csv')]
        print(f"✅ Found {len(csv_files)} CSV files in data/ directory")
    
    print("\n🚀 Starting NEPSE Signal Checker API...")
    print("📖 API Documentation: http://localhost:8000/docs")
    print("📊 Health Check: http://localhost:8000/health")
    print("📈 Tickers: http://localhost:8000/tickers")
    print("\nPress Ctrl+C to stop the server\n")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )