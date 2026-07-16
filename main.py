"""
NEPSE Signal Checker API - FastAPI application.
Provides endpoints for technical analysis and trading signals on NEPSE stocks.
"""

from fastapi import FastAPI, HTTPException, status, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from typing import List, Dict, Any, Optional
import pandas as pd
import logging
from pathlib import Path

from data_loader import load_data, list_available_tickers
from indicators import compute_rsi, compute_sma, generate_signal

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="NEPSE Signal Checker API",
    description="API for technical analysis and trading signals on NEPSE stocks",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Cache for tickers
_ticker_cache = None


@app.get("/", response_class=HTMLResponse)
async def home():
    """
    Serve the main UI page directly from templates/index.html.
    """
    try:
        # Try to load from templates directory
        template_path = Path("templates/index.html")
        if template_path.exists():
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
                return HTMLResponse(content=content)
        else:
            # Fallback: try to load from root directory
            ui_path = Path("ui.html")
            if ui_path.exists():
                with open(ui_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    return HTMLResponse(content=content)
            else:
                # Ultimate fallback
                return HTMLResponse(content="""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>NEPSE Signal Checker</title>
                    <style>
                        body { font-family: Arial, sans-serif; background: #0A0A1A; color: #E8E8F0; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
                        .container { text-align: center; padding: 40px; background: rgba(255,255,255,0.05); border-radius: 20px; border: 1px solid rgba(255,255,255,0.1); }
                        h1 { background: linear-gradient(135deg, #6C3CE1, #00D4AA); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
                        .info { color: #8A8AA0; margin: 20px 0; }
                        .btn { background: #6C3CE1; color: white; padding: 12px 30px; border: none; border-radius: 10px; cursor: pointer; text-decoration: none; display: inline-block; margin: 5px; }
                        .btn:hover { background: #5A2FC7; }
                        .btn-green { background: #00D4AA; }
                        .btn-green:hover { background: #00C49A; }
                    </style>
                </head>
                <body>
                    <div class="container">
                        <h1>🚀 NEPSE Signal Checker</h1>
                        <p class="info">API is running! Use the buttons below.</p>
                        <div>
                            <a href="/docs" class="btn">📖 API Docs</a>
                            <a href="/health" class="btn btn-green">❤️ Health Check</a>
                            <a href="/tickers" class="btn">📊 View Tickers</a>
                        </div>
                        <p style="color: #666; margin-top: 20px;">💡 Place your UI in templates/index.html</p>
                    </div>
                </body>
                </html>
                """)
    except Exception as e:
        logger.error(f"Error serving UI: {str(e)}")
        return HTMLResponse(content=f"<h1>Error loading UI</h1><p>{str(e)}</p>")


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    """
    try:
        data_dir = Path("data")
        if data_dir.exists():
            csv_count = len(list(data_dir.glob("*.csv")))
            data_status = f"ok ({csv_count} CSV files found)"
        else:
            data_status = "warning (data directory not found)"
        
        return {
            "status": "ok",
            "service": "NEPSE Signal Checker API",
            "data_status": data_status
        }
    except Exception as e:
        logger.error(f"Health check error: {str(e)}")
        return {"status": "degraded", "error": str(e)}


@app.get("/tickers")
async def get_tickers() -> Dict[str, Any]:
    """
    List all available tickers from the data/ directory.

    Returns:
        Dict with:
            - tickers: List[str]
            - count: int
    """
    global _ticker_cache

    try:
        tickers = list_available_tickers()
        _ticker_cache = tickers

        return {
            "tickers": tickers,
            "count": len(tickers)
        }

    except FileNotFoundError as e:
        logger.error(f"Data directory not found: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

    except Exception as e:
        logger.error(f"Error listing tickers: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing tickers: {str(e)}"
        )


@app.get("/tickers/count")
async def get_ticker_count() -> Dict[str, Any]:
    """
    Get count of available tickers (lightweight endpoint).
    """
    try:
        tickers = list_available_tickers()
        return {"count": len(tickers)}
    except Exception as e:
        logger.error(f"Error getting ticker count: {str(e)}")
        return {"count": 0, "error": str(e)}


@app.get("/signal/{ticker}")
async def get_signal(ticker: str) -> Dict[str, Any]:
    """
    Get trading signal for a specific ticker.
    """
    try:
        df = load_data(ticker)
        df = compute_rsi(df, period=14)
        df = compute_sma(df, window=20)
        df = compute_sma(df, window=50)
        signal_data = generate_signal(df, ticker)
        signal_data["data_points"] = len(df)
        signal_data["status"] = "success"
        
        logger.info(f"Signal generated for {ticker}: {signal_data['signal']}")
        return signal_data
        
    except FileNotFoundError as e:
        logger.warning(f"File not found for {ticker}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValueError as e:
        logger.warning(f"Value error for {ticker}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error processing ticker '{ticker}': {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing ticker '{ticker}': {str(e)}"
        )


@app.get("/history/{ticker}")
async def get_history(ticker: str, limit: Optional[int] = None) -> Dict[str, Any]:
    """
    Get historical indicator values for a specific ticker.
    """
    try:
        df = load_data(ticker)
        df = compute_rsi(df, period=14)
        df = compute_sma(df, window=20)
        df = compute_sma(df, window=50)
        
        df_clean = df.dropna(subset=['rsi', 'sma_20', 'sma_50']).reset_index(drop=True)
        
        if df_clean.empty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Not enough valid data after indicator calculation for ticker '{ticker}'."
            )
        
        if limit and limit > 0:
            df_clean = df_clean.tail(limit)
        
        history = []
        for _, row in df_clean.iterrows():
            history.append({
                "date": row['date'].strftime("%Y-%m-%d"),
                "close": round(row['close'], 2),
                "rsi": round(row['rsi'], 2) if pd.notna(row['rsi']) else None,
                "sma_20": round(row['sma_20'], 2) if pd.notna(row['sma_20']) else None,
                "sma_50": round(row['sma_50'], 2) if pd.notna(row['sma_50']) else None
            })
        
        logger.info(f"History retrieved for {ticker}: {len(history)} rows")
        return {
            "ticker": ticker,
            "total_rows": len(history),
            "history": history
        }
        
    except FileNotFoundError as e:
        logger.warning(f"File not found for {ticker}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValueError as e:
        logger.warning(f"Value error for {ticker}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error processing ticker '{ticker}': {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing ticker '{ticker}': {str(e)}"
        )


# Custom exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "status_code": exc.status_code}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": f"Internal server error: {str(exc)}", "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR}
    )


@app.on_event("startup")
async def startup_event():
    try:
        tickers = list_available_tickers()
        logger.info(f"API started with {len(tickers)} available tickers")
        if tickers:
            sample = tickers[:5] if len(tickers) > 5 else tickers
            logger.info(f"Sample tickers: {', '.join(sample)}{'...' if len(tickers) > 5 else ''}")
    except Exception as e:
        logger.warning(f"Could not load tickers on startup: {str(e)}")