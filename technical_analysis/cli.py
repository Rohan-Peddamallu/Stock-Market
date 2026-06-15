import sys
import os
import argparse
from .analyzer import StockAnalyzer
from .html_reporter import generate_html_report
import pandas as pd

def run():
    parser = argparse.ArgumentParser(description="Stock Technical Analysis Tool using Yahoo Finance")
    parser.add_argument("--file", default="ticker.txt", help="File containing list of tickers")
    parser.add_argument("ticker", nargs="?", help="Optional single stock ticker symbol")
    args = parser.parse_args()
    
    tickers = []
    
    if args.ticker:
        tickers.append(args.ticker)
    elif os.path.exists(args.file):
        with open(args.file, 'r') as f:
            for line in f:
                t = line.strip()
                if t:
                    tickers.append(t)
    else:
        print(f"Error: No ticker provided and {args.file} not found.")
        sys.exit(1)

    for ticker in tickers:
        print(f"\nFetching data and running technical analysis for '{ticker.upper()}'...")
        analyzer = StockAnalyzer(ticker)
        
        if not analyzer.fetch_data(period="1y"):
            print(f"Error: Could not retrieve sufficient data for ticker '{ticker.upper()}'.")
            continue
            
        summary = analyzer.run_analysis()
        chart_path = analyzer.plot_chart()
        html_path = generate_html_report(summary, chart_path)
        
        # Render Output
        print("=" * 65)
        print(f"TECHNICAL ANALYSIS REPORT FOR: {summary['ticker']} (As of: {summary['date']})")
        print("=" * 65)
        
        change_sign = "+" if summary['price_change'] >= 0 else ""
        print(f"Latest Close Price:   ${summary['latest_price']:.2f}")
        print(f"Daily Change:         {change_sign}${summary['price_change']:.2f} ({change_sign}{summary['pct_change']:.2f}%)")
        
        atr_val = summary['atr']
        atr_str = f"${atr_val:.2f}" if not pd.isna(atr_val) else "N/A"
        print(f"ATR (14-day):         {atr_str}")
        print("-" * 65)
        print(f"CONSENSUS RECOMMENDATION: {summary['recommendation']} (Score: {summary['score']:.1f})")
        print("-" * 65)
        print(f"HTML Report saved to:\n  {os.path.abspath(html_path)}")
        print("=" * 65)

if __name__ == "__main__":
    run()
