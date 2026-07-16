"""
Technical indicators module for NEPSE stock analysis.
Implements RSI (with Wilder's smoothing), SMA calculations, and generates trading signals.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional


def compute_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    Compute Relative Strength Index (RSI) using Wilder's smoothing method.
    
    RSI is a momentum oscillator that measures the speed and change of price movements.
    It ranges from 0 to 100 and is typically used to identify overbought (>70) 
    and oversold (<30) conditions.
    
    Wilder's Smoothing Formula (Exponential Moving Average style):
    ----------------------------------------
    Step 1: Calculate price changes:
        Delta = Close[t] - Close[t-1]
    
    Step 2: Separate gains and losses:
        Gain[t] = max(Delta, 0)
        Loss[t] = max(-Delta, 0)
    
    Step 3: Calculate Average Gain and Average Loss using Wilder's smoothing:
        For the first period (period = 14):
            Avg_Gain[period] = Sum of Gains over period / period
            Avg_Loss[period] = Sum of Losses over period / period
        
        For subsequent periods:
            Avg_Gain[t] = (Avg_Gain[t-1] * (period - 1) + Gain[t]) / period
            Avg_Loss[t] = (Avg_Loss[t-1] * (period - 1) + Loss[t]) / period
    
    Step 4: Calculate Relative Strength (RS):
        RS = Avg_Gain / Avg_Loss (if Avg_Loss > 0, else RS = infinity)
    
    Step 5: Calculate RSI:
        RSI = 100 - (100 / (1 + RS))
    
    Interpretation:
        - RSI > 70: Overbought (potential price decline)
        - RSI < 30: Oversold (potential price increase)
        - RSI between 30-70: Neutral
    
    Args:
        df (pd.DataFrame): DataFrame with 'close' column
        period (int): Lookback period for RSI calculation (default: 14, standard for Wilder's RSI)
        
    Returns:
        pd.DataFrame: Original DataFrame with added 'rsi' column
        
    Raises:
        ValueError: If DataFrame doesn't have 'close' column or insufficient rows
    """
    if 'close' not in df.columns:
        raise ValueError("DataFrame must contain a 'close' column")
    
    if len(df) < period + 1:
        raise ValueError(
            f"Insufficient rows for RSI calculation. Need at least {period + 1} rows, "
            f"but got {len(df)} rows."
        )
    
    # Calculate price differences
    delta = df['close'].diff()
    
    # Separate gains (positive changes) and losses (negative changes)
    # Gain = max(change, 0), Loss = max(-change, 0)
    gain = (delta.where(delta > 0, 0)).fillna(0)
    loss = (-delta.where(delta < 0, 0)).fillna(0)
    
    # Calculate Average Gain and Average Loss using Wilder's smoothing
    # Initialize with zeros
    avg_gain = pd.Series(index=df.index, dtype=float)
    avg_loss = pd.Series(index=df.index, dtype=float)
    
    # First average is simple average of the first 'period' values
    avg_gain.iloc[period] = gain.iloc[1:period+1].mean()
    avg_loss.iloc[period] = loss.iloc[1:period+1].mean()
    
    # Wilder's smoothing for subsequent periods
    # Formula: Avg[t] = (Avg[t-1] * (period - 1) + Value[t]) / period
    for i in range(period + 1, len(df)):
        avg_gain.iloc[i] = (avg_gain.iloc[i-1] * (period - 1) + gain.iloc[i]) / period
        avg_loss.iloc[i] = (avg_loss.iloc[i-1] * (period - 1) + loss.iloc[i]) / period
    
    # Calculate Relative Strength (RS)
    # Avoid division by zero: if avg_loss is 0, RS is infinite (RSI = 100)
    rs = avg_gain / avg_loss.where(avg_loss != 0, np.nan)
    
    # Calculate RSI = 100 - (100 / (1 + RS))
    # When avg_loss = 0, RSI = 100 (since RS = infinity)
    df['rsi'] = 100 - (100 / (1 + rs))
    
    # Handle the case where avg_loss is 0 (RSI = 100)
    df.loc[avg_loss == 0, 'rsi'] = 100
    
    # Handle the case where avg_gain is 0 (RSI = 0)
    df.loc[avg_gain == 0, 'rsi'] = 0
    
    return df


def compute_sma(df: pd.DataFrame, window: int) -> pd.DataFrame:
    """
    Compute Simple Moving Average (SMA) for the closing prices.
    
    SMA Formula:
    ------------
    SMA = (P1 + P2 + ... + Pn) / n
    
    Where:
        P = closing price at each period
        n = window size (number of periods)
    
    The SMA is a trend-following (lagging) indicator that smooths out price data
    by calculating the average price over a specific number of periods.
    
    Interpretation:
        - Price above SMA: Uptrend
        - Price below SMA: Downtrend
        - SMA crossover (20 vs 50): Used to identify trend changes
            - SMA_20 > SMA_50: Bullish (short-term momentum above long-term trend)
            - SMA_20 < SMA_50: Bearish (short-term momentum below long-term trend)
    
    Args:
        df (pd.DataFrame): DataFrame with 'close' column
        window (int): Window size for SMA calculation (e.g., 20 for 20-day SMA)
        
    Returns:
        pd.DataFrame: Original DataFrame with added 'sma_{window}' column
        
    Raises:
        ValueError: If DataFrame doesn't have 'close' column or insufficient rows
    """
    if 'close' not in df.columns:
        raise ValueError("DataFrame must contain a 'close' column")
    
    if len(df) < window:
        raise ValueError(
            f"Insufficient rows for SMA_{window} calculation. Need at least {window} rows, "
            f"but got {len(df)} rows."
        )
    
    # Calculate SMA using pandas rolling mean
    # The rolling() function creates a window of 'window' periods
    # The mean() function calculates the average of the window
    column_name = f'sma_{window}'
    df[column_name] = df['close'].rolling(window=window).mean()
    
    return df


def generate_signal(df: pd.DataFrame, ticker: str) -> Dict:
    """
    Generate trading signal based on RSI and SMA crossover analysis.
    
    Signal Logic:
    -------------
    1. RSI-based signal (Primary indicator for momentum):
       - RSI < 30: Oversold territory → Bullish bias (potential price increase)
       - RSI > 70: Overbought territory → Bearish bias (potential price decline)
       - 30 <= RSI <= 70: Neutral territory → No bias
    
    2. SMA-based signal (Confirmatory indicator for trend):
       - SMA_20 > SMA_50: Bullish crossover → Trend is up, confirms bullishness
       - SMA_20 < SMA_50: Bearish crossover → Trend is down, confirms bearishness
       - SMA_20 == SMA_50: Neutral crossover → No clear trend direction
    
    3. Combined Signal Logic:
       - STRONG BUY: RSI oversold AND SMA_20 > SMA_50 (both bullish)
       - BUY: RSI oversold OR (SMA_20 > SMA_50 and RSI neutral)
       - STRONG SELL: RSI overbought AND SMA_20 < SMA_50 (both bearish)
       - SELL: RSI overbought OR (SMA_20 < SMA_50 and RSI neutral)
       - HOLD: All other scenarios (conflicting or weak signals)
    
    The reasoning string is dynamically generated based on actual values
    to provide clear, actionable insight.
    
    Args:
        df (pd.DataFrame): DataFrame with 'date', 'close', 'rsi', 'sma_20', 'sma_50' columns
        ticker (str): Ticker symbol to include in the response
        
    Returns:
        Dict: Signal information including:
            - ticker: Ticker symbol
            - date: Latest date as string (YYYY-MM-DD)
            - close: Latest closing price
            - rsi: Latest RSI value (rounded to 2 decimals)
            - sma_20: Latest 20-day SMA (rounded to 2 decimals)
            - sma_50: Latest 50-day SMA (rounded to 2 decimals)
            - signal: 'BUY', 'SELL', or 'HOLD'
            - reasoning: Human-readable explanation of the signal
            
    Raises:
        ValueError: If required columns are missing or insufficient data
    """
    # Check for required columns
    required_columns = ['date', 'close', 'rsi', 'sma_20', 'sma_50']
    missing_columns = [col for col in required_columns if col not in df.columns]
    
    if missing_columns:
        raise ValueError(
            f"DataFrame missing required columns: {', '.join(missing_columns)}. "
            f"Please run compute_rsi and compute_sma (windows 20 and 50) first."
        )
    
    # Drop rows with NaN values (warmup period for indicators)
    df_clean = df.dropna(subset=['rsi', 'sma_20', 'sma_50'])
    
    if df_clean.empty:
        raise ValueError(
            "Insufficient data for signal generation after removing NaN values. "
            "Need at least 50 rows of data for complete indicator calculation."
        )
    
    # Get the latest row
    latest = df_clean.iloc[-1]
    
    # Extract values for signal generation
    rsi = latest['rsi']
    sma_20 = latest['sma_20']
    sma_50 = latest['sma_50']
    close = latest['close']
    date = latest['date']
    
    # --- Step 1: Determine RSI signal ---
    rsi_signal = None
    rsi_reason = ""
    
    if rsi < 30:
        rsi_signal = "OVERSOLD"
        rsi_reason = f"RSI is {rsi:.2f} (below 30, oversold territory)"
    elif rsi > 70:
        rsi_signal = "OVERBOUGHT"
        rsi_reason = f"RSI is {rsi:.2f} (above 70, overbought territory)"
    else:
        rsi_signal = "NEUTRAL"
        rsi_reason = f"RSI is {rsi:.2f} (neutral zone between 30-70)"
    
    # --- Step 2: Determine SMA crossover signal ---
    sma_signal = None
    sma_reason = ""
    
    # Compare SMA_20 and SMA_50 with a small tolerance for floating point
    tolerance = 0.001
    if sma_20 > sma_50 + tolerance:
        sma_signal = "BULLISH"
        sma_reason = f"SMA_20 ({sma_20:.2f}) > SMA_50 ({sma_50:.2f}) - bullish crossover"
    elif sma_20 < sma_50 - tolerance:
        sma_signal = "BEARISH"
        sma_reason = f"SMA_20 ({sma_20:.2f}) < SMA_50 ({sma_50:.2f}) - bearish crossover"
    else:
        sma_signal = "NEUTRAL"
        sma_reason = f"SMA_20 ({sma_20:.2f}) ≈ SMA_50 ({sma_50:.2f}) - no clear crossover"
    
    # --- Step 3: Generate combined signal and reasoning ---
    signal = "HOLD"
    reasoning_parts = [f"Analysis for {ticker} on {date.strftime('%Y-%m-%d')}:"]
    
    # RSI-based recommendation
    if rsi_signal == "OVERSOLD":
        reasoning_parts.append(f"✅ {rsi_reason} - suggests potential upward movement")
        # Check SMA for confirmation
        if sma_signal == "BULLISH":
            signal = "BUY"
            reasoning_parts.append(f"✅ {sma_reason} - confirms bullish trend")
            reasoning_parts.append("STRONG BUY signal: Both RSI oversold and SMA bullish crossover")
        elif sma_signal == "NEUTRAL":
            signal = "BUY"
            reasoning_parts.append(f"ℹ️ {sma_reason} - neutral trend")
            reasoning_parts.append("BUY signal: RSI oversold, but SMA crossover is neutral (weaker conviction)")
        else:  # BEARISH
            signal = "HOLD"
            reasoning_parts.append(f"❌ {sma_reason} - conflicting with RSI signal")
            reasoning_parts.append("HOLD signal: RSI suggests buying but bearish SMA crossover creates conflict")
            
    elif rsi_signal == "OVERBOUGHT":
        reasoning_parts.append(f"✅ {rsi_reason} - suggests potential downward movement")
        # Check SMA for confirmation
        if sma_signal == "BEARISH":
            signal = "SELL"
            reasoning_parts.append(f"✅ {sma_reason} - confirms bearish trend")
            reasoning_parts.append("STRONG SELL signal: Both RSI overbought and SMA bearish crossover")
        elif sma_signal == "NEUTRAL":
            signal = "SELL"
            reasoning_parts.append(f"ℹ️ {sma_reason} - neutral trend")
            reasoning_parts.append("SELL signal: RSI overbought, but SMA crossover is neutral (weaker conviction)")
        else:  # BULLISH
            signal = "HOLD"
            reasoning_parts.append(f"❌ {sma_reason} - conflicting with RSI signal")
            reasoning_parts.append("HOLD signal: RSI suggests selling but bullish SMA crossover creates conflict")
            
    else:  # RSI NEUTRAL
        reasoning_parts.append(f"ℹ️ {rsi_reason}")
        # RSI is neutral, so rely on SMA crossover for direction
        if sma_signal == "BULLISH":
            signal = "BUY"
            reasoning_parts.append(f"✅ {sma_reason} - confirms bullish trend")
            reasoning_parts.append("BUY signal: SMA bullish crossover with neutral RSI")
        elif sma_signal == "BEARISH":
            signal = "SELL"
            reasoning_parts.append(f"✅ {sma_reason} - confirms bearish trend")
            reasoning_parts.append("SELL signal: SMA bearish crossover with neutral RSI")
        else:  # NEUTRAL
            signal = "HOLD"
            reasoning_parts.append(f"ℹ️ {sma_reason} - no clear trend")
            reasoning_parts.append("HOLD signal: Both RSI and SMA are neutral")
    
    # Add price context
    reasoning_parts.append(f"Current close price: {close:.2f}")
    
    # Construct final reasoning string
    reasoning = " ".join(reasoning_parts)
    
    # Return signal dictionary
    return {
        "ticker": ticker,
        "date": date.strftime("%Y-%m-%d"),
        "close": round(close, 2),
        "rsi": round(rsi, 2),
        "sma_20": round(sma_20, 2),
        "sma_50": round(sma_50, 2),
        "signal": signal,
        "reasoning": reasoning
    }