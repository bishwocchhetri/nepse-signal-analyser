"""
Data loader module for NEPSE stock price data.
Handles loading and parsing CSV files from the data/ directory.
"""

import pandas as pd
from pathlib import Path
from typing import List, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_data(ticker: str) -> pd.DataFrame:
    """
    Load stock price data for a given ticker from CSV file.
    
    The CSV file should have columns: 
    published_date, open, high, low, close, per_change, traded_quantity, traded_amount, status
    
    Args:
        ticker (str): Stock ticker symbol (e.g., 'SKBBL', 'SIKLES')
        
    Returns:
        pd.DataFrame: DataFrame with stock price data, sorted by date ascending,
                     with 'published_date' renamed to 'date'
        
    Raises:
        FileNotFoundError: If the CSV file for the ticker doesn't exist
        ValueError: If the CSV file has fewer than 50 rows (insufficient for indicators)
        ValueError: If the CSV file is empty or missing required columns
        ValueError: If date parsing fails
        
    Data Processing Steps:
        1. Read CSV from data/{ticker}.csv
        2. Parse 'published_date' as datetime and rename to 'date'
        3. Sort by date ascending
        4. Drop duplicate dates, keeping the last occurrence
        5. Reset index
        6. Validate minimum row count (50 rows needed for SMA_50)
    """
    # Construct the file path - uppercase ticker for consistency
    ticker_upper = ticker.upper()
    file_path = Path("data") / f"{ticker_upper}.csv"
    
    # Check if file exists
    if not file_path.exists():
        # Try case-insensitive search for the file
        data_dir = Path("data")
        matching_files = list(data_dir.glob(f"*{ticker}*.csv"))
        if matching_files:
            file_path = matching_files[0]
            logger.info(f"Found matching file: {file_path.name} for ticker: {ticker}")
        else:
            raise FileNotFoundError(
                f"Data file for ticker '{ticker_upper}' not found at {file_path}. "
                f"Please ensure the file exists in the data/ directory with a .csv extension."
            )
    
    try:
        # Load the CSV file
        df = pd.read_csv(file_path)
        
        # Check if dataframe is empty
        if df.empty:
            raise ValueError(
                f"CSV file for ticker '{ticker_upper}' is empty. "
                f"Please provide valid data with at least 50 rows."
            )
        
        # Check for required columns
        required_columns = ['published_date', 'open', 'high', 'low', 'close', 
                           'per_change', 'traded_quantity', 'traded_amount', 'status']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            raise ValueError(
                f"CSV file for ticker '{ticker_upper}' is missing required columns: "
                f"{', '.join(missing_columns)}. "
                f"Found columns: {', '.join(df.columns.tolist())}"
            )
        
        # Parse published_date as datetime and rename to 'date'
        try:
            df['date'] = pd.to_datetime(df['published_date'])
        except Exception as e:
            raise ValueError(
                f"Error parsing 'published_date' column for ticker '{ticker_upper}': {str(e)}. "
                f"Expected format: YYYY-MM-DD"
            )
        
        # Drop the original published_date column (we now have 'date')
        df = df.drop('published_date', axis=1)
        
        # Sort by date ascending
        df = df.sort_values('date').reset_index(drop=True)
        
        # Drop duplicate dates, keeping the last occurrence
        # This handles cases where there might be duplicate entries for the same trading day
        df = df.drop_duplicates(subset=['date'], keep='last').reset_index(drop=True)
        
        # Validate minimum row count - need at least 50 rows for SMA_50 calculation
        if len(df) < 50:
            raise ValueError(
                f"Insufficient data for ticker '{ticker_upper}'. "
                f"Need at least 50 rows for reliable indicator calculation (SMA_50), "
                f"but got {len(df)} rows. Please provide more historical data."
            )
        
        # Ensure data types are correct for numeric columns
        numeric_columns = ['open', 'high', 'low', 'close', 'per_change', 
                          'traded_quantity', 'traded_amount']
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        logger.info(f"Successfully loaded data for {ticker_upper}: {len(df)} rows")
        return df
        
    except pd.errors.EmptyDataError:
        raise ValueError(
            f"CSV file for ticker '{ticker_upper}' is empty or malformed. "
            f"Please provide valid data with proper column headers."
        )
    except pd.errors.ParserError as e:
        raise ValueError(
            f"Error parsing CSV file for ticker '{ticker_upper}': {str(e)}. "
            f"Please ensure the file is properly formatted."
        )
    except Exception as e:
        # Re-raise with clear context if it's already a ValueError or FileNotFoundError
        if isinstance(e, (ValueError, FileNotFoundError)):
            raise
        raise ValueError(
            f"Unexpected error loading data for ticker '{ticker_upper}': {str(e)}"
        )


def list_available_tickers() -> List[str]:
    """
    List all available tickers from the data/ directory.
    
    Returns:
        List[str]: Sorted list of ticker symbols (without .csv extension)
        
    Raises:
        FileNotFoundError: If the data/ directory doesn't exist
    """
    data_dir = Path("data")
    
    if not data_dir.exists():
        raise FileNotFoundError(
            f"Data directory '{data_dir}' not found. "
            f"Please create a data/ directory with CSV files."
        )
    
    # Find all CSV files in the data directory
    csv_files = list(data_dir.glob("*.csv"))
    
    if not csv_files:
        logger.warning("No CSV files found in data/ directory")
        return []
    
    # Extract ticker symbols from filenames (remove .csv extension)
    # Use stem to get filename without extension
    tickers = [f.stem for f in csv_files]
    
    logger.info(f"Found {len(tickers)} ticker files: {', '.join(tickers[:5])}{'...' if len(tickers) > 5 else ''}")
    return sorted(tickers)


def get_ticker_info(ticker: str) -> dict:
    """
    Get basic information about a ticker without loading full data.
    
    Args:
        ticker (str): Stock ticker symbol
        
    Returns:
        dict: Basic information about the ticker
        
    Raises:
        FileNotFoundError: If the CSV file doesn't exist
    """
    ticker_upper = ticker.upper()
    file_path = Path("data") / f"{ticker_upper}.csv"
    
    if not file_path.exists():
        raise FileNotFoundError(f"Ticker '{ticker_upper}' not found")
    
    # Get file size and row count without loading full data
    file_size = file_path.stat().st_size
    
    # Quick peek at the data
    try:
        df = pd.read_csv(file_path, nrows=5)
        return {
            "ticker": ticker_upper,
            "file_size_bytes": file_size,
            "columns": df.columns.tolist(),
            "sample_rows": len(df)
        }
    except Exception:
        return {
            "ticker": ticker_upper,
            "file_size_bytes": file_size,
            "columns": [],
            "sample_rows": 0
        }