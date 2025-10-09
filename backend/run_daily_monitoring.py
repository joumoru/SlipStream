#!/usr/bin/env python
"""
Run Daily Watchlist Monitoring
Checks all stocks in 'monitoring' status for breakout conditions
Should be run daily after market close (4:30 PM ET)
"""

import sys
import os
from datetime import date

# Add backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.supabase_client import get_supabase_client
from monitoring.watchlist_monitor import WatchlistMonitor


def run_daily_monitoring(recipe_name='EMA Swing Breakout'):
    """
    Run daily monitoring for all watchlist picks
    
    Args:
        recipe_name: Name of recipe to monitor
    """
    print("\n" + "="*70)
    print("SLIPSTREAM DAILY WATCHLIST MONITORING")
    print(f"Date: {date.today()}")
    print("="*70 + "\n")
    
    # Get recipe from database
    supabase = get_supabase_client()
    recipe = supabase.get_recipe_by_name(recipe_name)
    
    if not recipe:
        print(f"❌ Recipe '{recipe_name}' not found!")
        return None
    
    recipe_id = recipe['id']
    
    # Initialize monitor
    monitor = WatchlistMonitor()
    
    # Run monitoring
    results = monitor.run_daily_monitoring(recipe_id)
    
    # Summary
    print("\n" + "="*70)
    print("DAILY MONITORING COMPLETE")
    print("="*70)
    
    if results.get('breakouts'):
        print(f"\n🎯 BREAKOUTS DETECTED: {len(results['breakouts'])}")
        for breakout in results['breakouts']:
            print(f"   • {breakout['ticker']} - READY TO BUY!")
        print("\n   ⚠️  Check your notifications and dashboard!")
    
    if results.get('monitoring'):
        print(f"\n⏳ Still Monitoring: {len(results['monitoring'])} stocks")
        for pick in results['monitoring']:
            print(f"   • {pick['ticker']}")
    
    if results.get('failed'):
        print(f"\n⚠️  Failed Consolidations: {len(results['failed'])}")
        for fail in results['failed']:
            print(f"   • {fail['ticker']} - {fail['reason']}")
    
    print()
    return results


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Run SlipStream daily watchlist monitoring')
    parser.add_argument('--recipe', default='EMA Swing Breakout', help='Recipe name')
    
    args = parser.parse_args()
    
    run_daily_monitoring(recipe_name=args.recipe)

