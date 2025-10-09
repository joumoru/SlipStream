#!/usr/bin/env python
"""
Run Monthly Screening
Finds stocks in consolidation and saves them to watchlist for monitoring
"""

import sys
import os
from datetime import date

# Add backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.supabase_client import get_supabase_client
from screening.screener import Screener


def run_screening_for_recipe(recipe_name='EMA Swing Breakout', test_mode=False, test_tickers=None):
    """
    Run screening for a recipe
    
    Args:
        recipe_name: Name of recipe to use
        test_mode: If True, only screen test_tickers
        test_tickers: List of tickers for testing (e.g., ['AAPL', 'NVDA'])
    """
    print("\n" + "="*70)
    print("SLIPSTREAM MONTHLY SCREENING")
    print("="*70 + "\n")
    
    # Get recipe from database
    supabase = get_supabase_client()
    recipe = supabase.get_recipe_by_name(recipe_name)
    
    if not recipe:
        print(f"❌ Recipe '{recipe_name}' not found!")
        return None
    
    print(f"📋 Recipe: {recipe['name']}")
    print(f"📅 Date: {date.today()}")
    print(f"🧪 Test Mode: {test_mode}")
    
    if test_mode and test_tickers:
        print(f"🎯 Test Tickers: {', '.join(test_tickers)}")
    
    print()
    
    # Initialize screener
    screener = Screener(recipe)
    
    if test_mode and test_tickers:
        # Test mode: screen only specified tickers
        print("Running test screening (won't save to database)...\n")
        candidates = screener.run_screening(universe=test_tickers, exclude_earnings=False)
        
        if not candidates:
            print("\n❌ No candidates found matching the pattern!")
            return []
        
        # Select top 3
        top_3 = screener.select_top_3(candidates)
        
        print("\n" + "="*70)
        print("TEST RESULTS (NOT SAVED):")
        print("="*70)
        for pick in top_3:
            print(f"\n{pick['rank']}. {pick['ticker']}")
            print(f"   Pivot: ${pick['pivot']:.2f}")
            print(f"   Current: ${pick['current_price']:.2f}")
            print(f"   Distance: {pick['distance_to_pivot_pct']:.1f}%")
            print(f"   ADR: {pick['adr_pct']:.1f}%")
        
        return top_3
    
    else:
        # Production mode: full screening and save
        print("Running FULL screening (this may take a while)...\n")
        print("⚠️  WARNING: This will scan thousands of stocks!")
        print("⚠️  This can take 30-60 minutes depending on API rate limits\n")
        
        confirm = input("Continue? (yes/no): ")
        if confirm.lower() != 'yes':
            print("Cancelled.")
            return None
        
        picks = screener.run_monthly_screening()
        
        if picks:
            print("\n" + "="*70)
            print("✅ SCREENING COMPLETE - Picks saved to database!")
            print("="*70)
            print(f"\nFound {len(picks)} picks in consolidation (status: 'monitoring')")
            print("\nThese stocks will be checked daily for breakout conditions.")
            print("You'll be notified when a breakout is detected!\n")
        
        return picks


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Run SlipStream monthly screening')
    parser.add_argument('--recipe', default='EMA Swing Breakout', help='Recipe name')
    parser.add_argument('--test', action='store_true', help='Test mode (requires --tickers)')
    parser.add_argument('--tickers', nargs='+', help='Test tickers (e.g., AAPL NVDA TSLA)')
    
    args = parser.parse_args()
    
    if args.test and not args.tickers:
        print("❌ Error: --test requires --tickers")
        print("Example: python run_screening.py --test --tickers AAPL NVDA TSLA")
        sys.exit(1)
    
    run_screening_for_recipe(
        recipe_name=args.recipe,
        test_mode=args.test,
        test_tickers=args.tickers
    )

