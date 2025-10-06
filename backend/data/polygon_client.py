"""
Polygon.io client for market data
"""

import os
import requests
from typing import Optional, Dict, List, Any
from datetime import datetime, date, timedelta
import pandas as pd
from decimal import Decimal

class PolygonClient:
    """Wrapper for Polygon.io API operations"""
    
    BASE_URL = "https://api.polygon.io"
    
    def __init__(self):
        self.api_key = os.getenv('POLYGON_API_KEY')
        if not self.api_key:
            raise ValueError("POLYGON_API_KEY must be set")
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make API request to Polygon.io"""
        if params is None:
            params = {}
        
        params['apiKey'] = self.api_key
        
        url = f"{self.BASE_URL}{endpoint}"
        response = requests.get(url, params=params)
        response.raise_for_status()
        
        return response.json()
    
    # ==================== AGGREGATES (OHLCV) ====================
    
    def get_aggregates(
        self,
        ticker: str,
        from_date: date,
        to_date: date,
        timespan: str = 'day',
        multiplier: int = 1
    ) -> pd.DataFrame:
        """
        Get aggregate bars (OHLCV) for a ticker
        
        Args:
            ticker: Stock ticker symbol
            from_date: Start date
            to_date: End date
            timespan: 'minute', 'hour', 'day', 'week', 'month', 'quarter', 'year'
            multiplier: Size of timespan multiplier
        
        Returns:
            DataFrame with columns: timestamp, open, high, low, close, volume
        """
        endpoint = f"/v2/aggs/ticker/{ticker}/range/{multiplier}/{timespan}/{from_date}/{to_date}"
        
        params = {
            'adjusted': 'true',
            'sort': 'asc',
            'limit': 50000
        }
        
        data = self._make_request(endpoint, params)
        
        if 'results' not in data or not data['results']:
            return pd.DataFrame()
        
        df = pd.DataFrame(data['results'])
        
        # Rename columns to standard names
        df = df.rename(columns={
            't': 'timestamp',
            'o': 'open',
            'h': 'high',
            'l': 'low',
            'c': 'close',
            'v': 'volume',
            'vw': 'vwap',
            'n': 'transactions'
        })
        
        # Convert timestamp from milliseconds to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['date'] = df['timestamp'].dt.date
        
        return df
    
    def get_daily_bars(self, ticker: str, days: int = 60) -> pd.DataFrame:
        """Get daily bars for the last N days"""
        to_date = date.today()
        from_date = to_date - timedelta(days=days + 30)  # Extra buffer for weekends/holidays
        
        df = self.get_aggregates(ticker, from_date, to_date, timespan='day')
        
        # Keep only the last N trading days
        if not df.empty:
            df = df.tail(days)
        
        return df
    
    def get_previous_close(self, ticker: str) -> Optional[Dict]:
        """Get previous day's close for a ticker"""
        endpoint = f"/v2/aggs/ticker/{ticker}/prev"
        
        try:
            data = self._make_request(endpoint)
            if 'results' in data and data['results']:
                result = data['results'][0]
                return {
                    'ticker': result.get('T'),
                    'close': result.get('c'),
                    'high': result.get('h'),
                    'low': result.get('l'),
                    'open': result.get('o'),
                    'volume': result.get('v'),
                    'timestamp': datetime.fromtimestamp(result.get('t') / 1000)
                }
        except Exception as e:
            print(f"Error fetching previous close for {ticker}: {e}")
        
        return None
    
    # ==================== TICKER DETAILS ====================
    
    def get_ticker_details(self, ticker: str) -> Optional[Dict]:
        """Get ticker details (company info, market cap, etc.)"""
        endpoint = f"/v3/reference/tickers/{ticker}"
        
        try:
            data = self._make_request(endpoint)
            if 'results' in data:
                result = data['results']
                return {
                    'ticker': result.get('ticker'),
                    'name': result.get('name'),
                    'market_cap': result.get('market_cap'),
                    'primary_exchange': result.get('primary_exchange'),
                    'type': result.get('type'),
                    'currency': result.get('currency_name'),
                    'description': result.get('description'),
                    'homepage_url': result.get('homepage_url'),
                    'total_employees': result.get('total_employees'),
                    'list_date': result.get('list_date'),
                    'sic_description': result.get('sic_description'),
                    'locale': result.get('locale'),
                    'active': result.get('active')
                }
        except Exception as e:
            print(f"Error fetching ticker details for {ticker}: {e}")
        
        return None
    
    def get_all_tickers(
        self,
        market: str = 'stocks',
        active: bool = True,
        limit: int = 1000
    ) -> List[Dict]:
        """Get all available tickers"""
        endpoint = "/v3/reference/tickers"
        
        params = {
            'market': market,
            'active': active,
            'limit': limit
        }
        
        all_results = []
        next_url = None
        
        while True:
            if next_url:
                # Use next_url directly (already includes apiKey)
                response = requests.get(next_url)
                response.raise_for_status()
                data = response.json()
            else:
                data = self._make_request(endpoint, params)
            
            if 'results' in data:
                all_results.extend(data['results'])
            
            # Check for pagination
            if 'next_url' in data and len(all_results) < limit:
                next_url = data['next_url']
            else:
                break
        
        return all_results[:limit]
    
    # ==================== NEWS ====================
    
    def get_ticker_news(
        self,
        ticker: Optional[str] = None,
        limit: int = 10,
        order: str = 'desc'
    ) -> List[Dict]:
        """Get news articles for a ticker"""
        endpoint = "/v2/reference/news"
        
        params = {
            'limit': limit,
            'order': order
        }
        
        if ticker:
            params['ticker'] = ticker
        
        try:
            data = self._make_request(endpoint, params)
            if 'results' in data:
                return [{
                    'id': article.get('id'),
                    'title': article.get('title'),
                    'author': article.get('author'),
                    'published_utc': article.get('published_utc'),
                    'article_url': article.get('article_url'),
                    'tickers': article.get('tickers', []),
                    'amp_url': article.get('amp_url'),
                    'image_url': article.get('image_url'),
                    'description': article.get('description'),
                    'keywords': article.get('keywords', [])
                } for article in data['results']]
        except Exception as e:
            print(f"Error fetching news: {e}")
        
        return []
    
    # ==================== MARKET STATUS ====================
    
    def get_market_status(self) -> Dict:
        """Get current market status"""
        endpoint = "/v1/marketstatus/now"
        
        try:
            data = self._make_request(endpoint)
            return {
                'market': data.get('market'),
                'server_time': data.get('serverTime'),
                'exchanges': data.get('exchanges', {}),
                'currencies': data.get('currencies', {})
            }
        except Exception as e:
            print(f"Error fetching market status: {e}")
            return {}
    
    # ==================== MARKET HOLIDAYS ====================
    
    def get_market_holidays(self) -> List[Dict]:
        """Get market holidays"""
        endpoint = "/v1/marketstatus/upcoming"
        
        try:
            data = self._make_request(endpoint)
            return data if isinstance(data, list) else []
        except Exception as e:
            print(f"Error fetching market holidays: {e}")
            return []
    
    # ==================== SNAPSHOTS ====================
    
    def get_snapshot(self, ticker: str) -> Optional[Dict]:
        """Get real-time snapshot for a ticker"""
        endpoint = f"/v2/snapshot/locale/us/markets/stocks/tickers/{ticker}"
        
        try:
            data = self._make_request(endpoint)
            if 'ticker' in data:
                result = data['ticker']
                return {
                    'ticker': result.get('ticker'),
                    'day': result.get('day', {}),
                    'prev_day': result.get('prevDay', {}),
                    'min': result.get('min', {}),
                    'updated': result.get('updated')
                }
        except Exception as e:
            print(f"Error fetching snapshot for {ticker}: {e}")
        
        return None
    
    # ==================== TECHNICAL INDICATORS (Helper Methods) ====================
    
    def calculate_ema(self, df: pd.DataFrame, period: int, column: str = 'close') -> pd.Series:
        """Calculate Exponential Moving Average"""
        return df[column].ewm(span=period, adjust=False).mean()
    
    def calculate_sma(self, df: pd.DataFrame, period: int, column: str = 'close') -> pd.Series:
        """Calculate Simple Moving Average"""
        return df[column].rolling(window=period).mean()
    
    def calculate_volume_avg(self, df: pd.DataFrame, period: int = 20) -> pd.Series:
        """Calculate average volume"""
        return df['volume'].rolling(window=period).mean()
    
    def calculate_adr(self, df: pd.DataFrame, period: int = 20) -> float:
        """
        Calculate Average Daily Range (ADR) as percentage
        ADR = average((high - low) / close) over period
        """
        if df.empty or len(df) < period:
            return 0.0
        
        daily_range_pct = ((df['high'] - df['low']) / df['close']) * 100
        return daily_range_pct.tail(period).mean()
    
    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add common technical indicators to DataFrame"""
        if df.empty:
            return df
        
        # EMAs
        df['ema10'] = self.calculate_ema(df, 10)
        df['ema20'] = self.calculate_ema(df, 20)
        df['ema50'] = self.calculate_ema(df, 50)
        
        # Volume average
        df['volume_avg_20'] = self.calculate_volume_avg(df, 20)
        
        # Daily range percentage
        df['daily_range_pct'] = ((df['high'] - df['low']) / df['close']) * 100
        
        # Price change percentage
        df['change_pct'] = df['close'].pct_change() * 100
        
        return df


# Singleton instance
_client = None

def get_polygon_client() -> PolygonClient:
    """Get or create Polygon client instance"""
    global _client
    if _client is None:
        _client = PolygonClient()
    return _client
