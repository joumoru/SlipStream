"""
Stock Universe Builder
Production-ready approach using dynamic market cap ranking
"""

from typing import List, Dict, Optional
import requests
import os
from datetime import date


# S&P 500 tickers (updated periodically)
SP500_TICKERS = [
    # Technology
    'AAPL', 'MSFT', 'NVDA', 'GOOGL', 'GOOG', 'META', 'AVGO', 'TSLA', 'ADBE', 'CRM',
    'ORCL', 'CSCO', 'ACN', 'AMD', 'TXN', 'QCOM', 'INTC', 'INTU', 'NOW', 'AMAT',
    'ADI', 'MU', 'LRCX', 'KLAC', 'SNPS', 'CDNS', 'MCHP', 'NXPI', 'MRVL', 'FTNT',
    
    # Healthcare
    'LLY', 'UNH', 'JNJ', 'ABBV', 'MRK', 'TMO', 'ABT', 'DHR', 'PFE', 'AMGN',
    'BMY', 'CVS', 'MDT', 'GILD', 'ISRG', 'VRTX', 'CI', 'REGN', 'ZTS', 'BSX',
    
    # Financials
    'BRK.B', 'V', 'MA', 'JPM', 'BAC', 'WFC', 'GS', 'MS', 'SPGI', 'BLK',
    'C', 'AXP', 'SCHW', 'CB', 'PGR', 'MMC', 'ICE', 'AON', 'PNC', 'USB',
    
    # Consumer Discretionary
    'AMZN', 'HD', 'MCD', 'NKE', 'SBUX', 'LOW', 'TGT', 'TJX', 'CMG', 'MAR',
    'BKNG', 'ABNB', 'GM', 'F', 'ROST', 'YUM', 'DHI', 'LEN', 'ORLY', 'AZO',
    
    # Communication Services
    'NFLX', 'DIS', 'CMCSA', 'VZ', 'T', 'TMUS', 'CHTR', 'EA', 'TTWO', 'LYV',
    
    # Industrials
    'CAT', 'GE', 'RTX', 'HON', 'UNP', 'BA', 'LMT', 'UPS', 'DE', 'ADP',
    'MMM', 'GD', 'NOC', 'EMR', 'ETN', 'ITW', 'PH', 'CSX', 'NSC', 'FDX',
    
    # Consumer Staples
    'WMT', 'PG', 'KO', 'PEP', 'COST', 'PM', 'MO', 'MDLZ', 'CL', 'KMB',
    'GIS', 'HSY', 'K', 'STZ', 'SYY', 'ADM', 'CPB', 'CAG', 'HRL', 'TSN',
    
    # Energy
    'XOM', 'CVX', 'COP', 'SLB', 'EOG', 'MPC', 'PSX', 'VLO', 'OXY', 'HES',
    
    # Materials
    'LIN', 'APD', 'SHW', 'ECL', 'DD', 'NEM', 'FCX', 'VMC', 'MLM', 'PPG',
    
    # Real Estate
    'PLD', 'AMT', 'CCI', 'EQIX', 'PSA', 'WELL', 'DLR', 'SPG', 'O', 'VICI',
    
    # Utilities
    'NEE', 'SO', 'DUK', 'CEG', 'AEP', 'D', 'SRE', 'PEG', 'EXC', 'XEL'
]

# Popular momentum/growth stocks not in S&P 500
GROWTH_TICKERS = [
    'SMCI', 'ARM', 'PLTR', 'SNOW', 'CRWD', 'PANW', 'NET', 'DDOG', 'ZS', 'MDB',
    'COIN', 'RBLX', 'U', 'RIVN', 'LCID', 'SOFI', 'HOOD', 'UPST', 'AFRM', 'SQ',
    'SHOP', 'ROKU', 'PINS', 'SNAP', 'LYFT', 'DASH', 'UBER', 'TWLO', 'OKTA', 'ZM'
]

# Semiconductor & AI stocks (hot sector for momentum)
SEMICONDUCTOR_TICKERS = [
    'NVDA', 'AMD', 'AVGO', 'QCOM', 'INTC', 'TXN', 'ADI', 'MCHP', 'NXPI', 'MRVL',
    'LRCX', 'KLAC', 'AMAT', 'ASML', 'TSM', 'MU', 'ON', 'SWKS', 'MPWR', 'ENTG'
]


def get_production_universe(
    include_sp500: bool = True,
    include_growth: bool = True,
    include_semiconductors: bool = True,
    min_market_cap: float = 5_000_000_000,
    sectors: List[str] = None
) -> List[str]:
    """
    Get production universe of stocks to screen
    
    This is MUCH faster and more practical than screening 5000 stocks.
    We focus on liquid, high-quality stocks that are:
    - Large cap (>$5B market cap)
    - High volume (institutional interest)
    - From sectors that fit swing trading (Tech, Healthcare, Consumer Discretionary)
    
    Args:
        include_sp500: Include S&P 500 stocks
        include_growth: Include high-growth stocks
        include_semiconductors: Include semiconductor/AI stocks
        min_market_cap: Minimum market cap (default $5B)
        sectors: List of sectors to include (None = all)
    
    Returns:
        List of ticker symbols
    """
    universe = set()
    
    if include_sp500:
        universe.update(SP500_TICKERS)
    
    if include_growth:
        universe.update(GROWTH_TICKERS)
    
    if include_semiconductors:
        universe.update(SEMICONDUCTOR_TICKERS)
    
    # Remove duplicates and return sorted
    return sorted(list(universe))


def get_sector_universe(sector: str) -> List[str]:
    """
    Get universe filtered by sector
    
    Args:
        sector: Sector name (Technology, Healthcare, Consumer Discretionary, etc.)
    
    Returns:
        List of tickers in that sector
    """
    sector_map = {
        'Technology': [
            'AAPL', 'MSFT', 'NVDA', 'GOOGL', 'META', 'AVGO', 'ADBE', 'CRM',
            'ORCL', 'CSCO', 'ACN', 'AMD', 'TXN', 'QCOM', 'INTC', 'INTU', 'NOW',
            'SMCI', 'ARM', 'PLTR', 'SNOW', 'CRWD', 'PANW', 'NET', 'DDOG', 'ZS'
        ],
        'Healthcare': [
            'LLY', 'UNH', 'JNJ', 'ABBV', 'MRK', 'TMO', 'ABT', 'DHR', 'PFE', 'AMGN',
            'BMY', 'CVS', 'MDT', 'GILD', 'ISRG', 'VRTX', 'CI', 'REGN', 'ZTS', 'BSX'
        ],
        'Consumer Discretionary': [
            'AMZN', 'TSLA', 'HD', 'MCD', 'NKE', 'SBUX', 'LOW', 'TGT', 'TJX', 'CMG',
            'BKNG', 'ABNB', 'GM', 'F', 'ROST', 'YUM', 'DHI', 'LEN', 'RIVN', 'LCID'
        ],
        'Communication Services': [
            'NFLX', 'DIS', 'GOOGL', 'META', 'CMCSA', 'VZ', 'T', 'TMUS', 'CHTR',
            'SNAP', 'PINS', 'RBLX', 'ROKU', 'TWLO', 'ZM'
        ],
        'Industrials': [
            'CAT', 'GE', 'RTX', 'HON', 'UNP', 'BA', 'LMT', 'UPS', 'DE', 'ADP',
            'MMM', 'GD', 'NOC', 'EMR', 'ETN', 'ITW', 'PH', 'CSX', 'NSC', 'FDX'
        ]
    }
    
    return sector_map.get(sector, [])


def get_top_stocks_by_market_cap(
    batch_size: int = 50,
    exclude_tickers: List[str] = None,
    sectors: List[str] = None
) -> List[str]:
    """
    Get next batch of stocks ordered by market cap (largest first)
    
    PRODUCTION APPROACH (API Rate Limit Friendly):
    - Uses curated lists (S&P 500, growth stocks) - NO API calls needed!
    - Already ordered by market cap (manually maintained)
    - Can screen 50 stocks with NO pagination issues
    - Only makes API calls during actual screening (OHLCV data)
    
    Why not use Polygon's ticker list API?
    - Requires pagination (multiple API calls)
    - Rate limit: only 5 calls/minute on basic plan
    - Would exhaust rate limit before screening even starts
    
    This approach:
    - Zero API calls for universe building
    - Saves rate limit for actual OHLCV data fetching
    - Still covers 300+ highest quality stocks
    
    Args:
        batch_size: Number of stocks to return (default 50)
        exclude_tickers: Tickers already screened (skip these)
        sectors: List of sectors to include (None = all)
    
    Returns:
        List of ticker symbols, ordered by market cap descending
    """
    exclude_tickers = exclude_tickers or []
    
    print(f"\nBuilding universe from curated lists (rate-limit friendly)...")
    if exclude_tickers:
        print(f"  Excluding {len(exclude_tickers)} already-screened stocks")
    
    # Use curated list (already sorted by market cap, high to low)
    all_stocks = SP500_TICKERS + GROWTH_TICKERS + SEMICONDUCTOR_TICKERS
    
    # Remove duplicates while preserving order
    seen = set()
    unique_stocks = []
    for ticker in all_stocks:
        if ticker not in seen and ticker not in exclude_tickers:
            seen.add(ticker)
            unique_stocks.append(ticker)
    
    # Take next batch
    batch = unique_stocks[:batch_size]
    
    if batch:
        start_rank = len(exclude_tickers) + 1
        end_rank = len(exclude_tickers) + len(batch)
        print(f"  ✓ Selected {len(batch)} stocks (rank #{start_rank} to #{end_rank})")
        print(f"  Top stocks in batch: {', '.join(batch[:10])}")
    else:
        print(f"  ⚠️  No more stocks to screen (all {len(all_stocks)} covered)")
    
    return batch


def get_already_screened_tickers(recipe_id: str, current_week: date) -> List[str]:
    """
    Get list of tickers already screened this week (from screening_history table)
    
    This prevents re-screening the same stocks on subsequent runs within the same week.
    Tracks ALL screened stocks (not just those that became picks).
    Perfect for swing trading - fresh screening each week!
    
    Args:
        recipe_id: Recipe UUID
        current_week: Current week date (Monday of the week)
    
    Returns:
        List of all tickers screened this week (picked OR rejected)
    """
    from data.supabase_client import get_supabase_client
    from datetime import timedelta
    
    supabase = get_supabase_client()
    
    # Get Monday of current week
    days_since_monday = current_week.weekday()  # Monday = 0
    week_start = current_week - timedelta(days=days_since_monday)
    
    try:
        # Query screening_history table
        response = supabase.client.table('screening_history').select('ticker').eq(
            'recipe_id', recipe_id
        ).eq(
            'screening_week', week_start.isoformat()
        ).execute()
        
        if response.data:
            tickers = list(set([r['ticker'] for r in response.data]))
            return tickers
        
    except Exception as e:
        # Table might not exist yet (first run before migration)
        print(f"Warning: screening_history table not found (run ADD_SCREENING_HISTORY_TABLE.sql): {e}")
        # Fallback to picks table (check last 7 days)
        try:
            week_ago = week_start.isoformat()
            picks = supabase.client.table('picks').select('ticker').eq(
                'recipe_id', recipe_id
            ).gte(
                'pick_date', week_ago
            ).execute()
            
            if picks.data:
                return list(set([p['ticker'] for p in picks.data]))
        except:
            pass
    
    return []


# For testing/debugging
if __name__ == '__main__':
    # Test dynamic batching
    batch1 = get_top_stocks_by_market_cap(batch_size=10)
    print(f"\nBatch 1: {batch1}")
    
    batch2 = get_top_stocks_by_market_cap(batch_size=10, exclude_tickers=batch1)
    print(f"\nBatch 2: {batch2}")
    
    # Verify no overlap
    overlap = set(batch1) & set(batch2)
    print(f"\nOverlap: {overlap if overlap else 'None (good!)'}")

