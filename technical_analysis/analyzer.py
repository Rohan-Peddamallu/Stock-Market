import os
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Headless backend to avoid GUI threads issues
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from .indicators import (
    calculate_sma,
    calculate_ema,
    calculate_rsi,
    calculate_macd,
    calculate_bollinger_bands,
    calculate_atr
)

class StockAnalyzer:
    def __init__(self, ticker: str):
        self.ticker = ticker.upper().strip()
        self.df = None
        self.summary = {}

    def fetch_data(self, period: str = "1y", interval: str = "1d") -> bool:
        """
        Fetch historical data from Yahoo Finance.
        Returns True if successful, False otherwise.
        """
        try:
            cache_file = os.path.join("data", f"{self.ticker}.csv")
            
            if os.path.exists(cache_file):
                # Load cache
                df = pd.read_csv(cache_file, index_col=0, parse_dates=True)
                df.index = pd.to_datetime(df.index, utc=True)
                
                # Fetch recent data to ensure we are up to date
                last_date = df.index.max()
                ticker_obj = yf.Ticker(self.ticker)
                
                # Fetch data starting from a few days before the last date to handle weekends/holidays gracefully
                start_date = (last_date - pd.Timedelta(days=5)).strftime('%Y-%m-%d')
                new_data = ticker_obj.history(start=start_date, interval=interval)
                if not new_data.empty:
                    new_data.index = pd.to_datetime(new_data.index, utc=True)
                    df = pd.concat([df, new_data])
                    df = df[~df.index.duplicated(keep='last')]
                    df.sort_index(inplace=True)
            else:
                ticker_obj = yf.Ticker(self.ticker)
                df = ticker_obj.history(period=period, interval=interval)
                if not df.empty:
                    df.index = pd.to_datetime(df.index, utc=True)
            
            # yfinance might return empty DataFrame if ticker is invalid
            if df is None or df.empty or len(df) < 50:  # Need at least some history for moving averages
                return False
            
            # Save back to cache
            df.to_csv(cache_file)
            
            self.df = df
            return True
        except Exception as e:
            print(f"Error fetching data for ticker '{self.ticker}': {e}")
            return False

    def run_analysis(self) -> dict:
        """
        Calculate all technical indicators and generate signals.
        """
        if self.df is None:
            raise ValueError("No data loaded. Call fetch_data() first.")

        df = self.df.copy()
        
        # Calculate indicators
        df['SMA_20'] = calculate_sma(df, window=20)
        df['SMA_50'] = calculate_sma(df, window=50)
        df['SMA_200'] = calculate_sma(df, window=200)
        df['EMA_20'] = calculate_ema(df, window=20)
        
        df['RSI_14'] = calculate_rsi(df, window=14)
        
        macd_df = calculate_macd(df)
        df['MACD'] = macd_df['MACD']
        df['MACD_Signal'] = macd_df['MACD_Signal']
        df['MACD_Hist'] = macd_df['MACD_Hist']
        
        bb_df = calculate_bollinger_bands(df, window=20)
        df['BB_Upper'] = bb_df['BB_Upper']
        df['BB_Middle'] = bb_df['BB_Middle']
        df['BB_Lower'] = bb_df['BB_Lower']
        
        df['ATR_14'] = calculate_atr(df, window=14)
        
        self.df = df
        
        # Analyze current state (last row with complete computations)
        # Drop rows with NaNs in critical indicators (like SMA_200 requires 200 periods)
        valid_df = df.dropna(subset=['SMA_200', 'RSI_14', 'MACD', 'BB_Upper', 'ATR_14'])
        
        if valid_df.empty:
            # If not enough data for SMA_200, fallback to last available row of the original DataFrame
            # and use whatever columns are available.
            latest = df.iloc[-1]
        else:
            latest = valid_df.iloc[-1]
            
        prev = df.iloc[df.index.get_loc(latest.name) - 1] if df.index.get_loc(latest.name) > 0 else latest

        # Price Info
        price = latest['Close']
        prev_price = prev['Close']
        price_change = price - prev_price
        pct_change = (price_change / prev_price) * 100 if prev_price != 0 else 0

        # Technical Signal Evaluation
        signals = []
        score = 0  # +1 for bullish, -1 for bearish, 0 for neutral

        # 1. Moving Averages
        ma_signal = "Neutral"
        ma_details = ""
        if not pd.isna(latest['SMA_50']) and not pd.isna(latest['SMA_200']):
            # Crossings (Golden / Death Cross)
            if prev['SMA_50'] <= prev['SMA_200'] and latest['SMA_50'] > latest['SMA_200']:
                ma_signal = "Strong Bullish"
                ma_details = "Golden Cross (SMA 50 crossed above SMA 200)"
                score += 2
            elif prev['SMA_50'] >= prev['SMA_200'] and latest['SMA_50'] < latest['SMA_200']:
                ma_signal = "Strong Bearish"
                ma_details = "Death Cross (SMA 50 crossed below SMA 200)"
                score -= 2
            else:
                # Current state
                if price > latest['SMA_50'] and latest['SMA_50'] > latest['SMA_200']:
                    ma_signal = "Bullish"
                    ma_details = "Price > SMA 50 > SMA 200 (Uptrend)"
                    score += 1
                elif price < latest['SMA_50'] and latest['SMA_50'] < latest['SMA_200']:
                    ma_signal = "Bearish"
                    ma_details = "Price < SMA 50 < SMA 200 (Downtrend)"
                    score -= 1
                else:
                    ma_signal = "Neutral"
                    ma_details = "MAs are mixed or consolidating"
        
        signals.append({"indicator": "Moving Averages", "status": ma_signal, "details": ma_details})

        # 2. RSI
        rsi_val = latest['RSI_14']
        rsi_signal = "Neutral"
        rsi_details = f"RSI is {rsi_val:.2f}"
        if not pd.isna(rsi_val):
            if rsi_val >= 70:
                rsi_signal = "Overbought"
                rsi_details = f"RSI is {rsi_val:.2f} (Overbought, potential pullback)"
                score -= 1
            elif rsi_val <= 30:
                rsi_signal = "Oversold"
                rsi_details = f"RSI is {rsi_val:.2f} (Oversold, potential bounce)"
                score += 1
            else:
                rsi_signal = "Neutral"
                rsi_details = f"RSI is {rsi_val:.2f} (Neutral zone)"
        signals.append({"indicator": "RSI (14)", "status": rsi_signal, "details": rsi_details})

        # 3. MACD
        macd_val = latest['MACD']
        macd_sig = latest['MACD_Signal']
        macd_signal = "Neutral"
        macd_details = ""
        if not pd.isna(macd_val) and not pd.isna(macd_sig):
            # Crossovers
            if prev['MACD'] <= prev['MACD_Signal'] and macd_val > macd_sig:
                macd_signal = "Bullish Crossover"
                macd_details = "MACD line crossed above Signal line (Bullish momentum)"
                score += 1
            elif prev['MACD'] >= prev['MACD_Signal'] and macd_val < macd_sig:
                macd_signal = "Bearish Crossover"
                macd_details = "MACD line crossed below Signal line (Bearish momentum)"
                score -= 1
            else:
                # State based
                if macd_val > macd_sig:
                    macd_signal = "Bullish"
                    macd_details = "MACD is above Signal line"
                    score += 0.5
                else:
                    macd_signal = "Bearish"
                    macd_details = "MACD is below Signal line"
                    score -= 0.5
        signals.append({"indicator": "MACD", "status": macd_signal, "details": macd_details})

        # 4. Bollinger Bands
        bb_signal = "Neutral"
        bb_details = ""
        upper_b = latest['BB_Upper']
        lower_b = latest['BB_Lower']
        if not pd.isna(upper_b) and not pd.isna(lower_b):
            if price >= upper_b:
                bb_signal = "Overextended High"
                bb_details = f"Price ({price:.2f}) above Upper Band ({upper_b:.2f})"
                score -= 1
            elif price <= lower_b:
                bb_signal = "Overextended Low"
                bb_details = f"Price ({price:.2f}) below Lower Band ({lower_b:.2f})"
                score += 1
            else:
                bb_signal = "Neutral"
                bb_details = f"Price is within Bollinger Bands [{lower_b:.2f} - {upper_b:.2f}]"
        signals.append({"indicator": "Bollinger Bands", "status": bb_signal, "details": bb_details})

        # Overall Recommendation Consensus
        # Score ranges:
        # Strong Buy: Score >= 2
        # Buy: 0.5 <= Score < 2
        # Hold: -0.5 < Score < 0.5
        # Sell: -2 < Score <= -0.5
        # Strong Sell: Score <= -2
        if score >= 2:
            recommendation = "STRONG BUY"
        elif score >= 0.5:
            recommendation = "BUY"
        elif score <= -2:
            recommendation = "STRONG SELL"
        elif score <= -0.5:
            recommendation = "SELL"
        else:
            recommendation = "HOLD"

        self.summary = {
            "ticker": self.ticker,
            "latest_price": price,
            "price_change": price_change,
            "pct_change": pct_change,
            "rsi": rsi_val,
            "atr": latest['ATR_14'],
            "signals": signals,
            "score": score,
            "recommendation": recommendation,
            "date": latest.name.strftime('%Y-%m-%d') if hasattr(latest.name, 'strftime') else str(latest.name)
        }
        
        return self.summary

    def plot_chart(self, filename: str = None) -> str:
        """
        Plot a professional multi-panel technical analysis chart and save it as an image.
        Returns the filename where the chart is saved.
        """
        if self.df is None:
            raise ValueError("No analysis run yet. Run run_analysis() first.")

        if filename is None:
            filename = os.path.join("output", f"{self.ticker}_technical_analysis.png")

        # Use recent 6 months for clear visualization on the chart
        plot_df = self.df.tail(126) # ~6 months of trading days
        
        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 10), sharex=True, 
                                           gridspec_kw={'height_ratios': [3, 1, 1]})
        
        # 1. Price and Bollinger Bands / MAs
        ax1.plot(plot_df.index, plot_df['Close'], label='Close Price', color='#1f77b4', linewidth=2)
        ax1.plot(plot_df.index, plot_df['SMA_50'], label='SMA 50', color='#ff7f0e', linestyle='--', linewidth=1.2)
        ax1.plot(plot_df.index, plot_df['SMA_200'], label='SMA 200', color='#2ca02c', linestyle='-', linewidth=1.5)
        
        # Bollinger Bands fill
        ax1.plot(plot_df.index, plot_df['BB_Upper'], color='gray', linestyle=':', alpha=0.5)
        ax1.plot(plot_df.index, plot_df['BB_Lower'], color='gray', linestyle=':', alpha=0.5)
        ax1.fill_between(plot_df.index, plot_df['BB_Lower'], plot_df['BB_Upper'], color='gray', alpha=0.1, label='BB (20,2)')
        
        ax1.set_title(f"{self.ticker} Technical Analysis Chart (6 Months)", fontsize=14, fontweight='bold')
        ax1.set_ylabel('Price (USD)', fontsize=10)
        ax1.grid(True, alpha=0.3)
        ax1.legend(loc='upper left')
        
        # Annotate latest price
        latest_price = plot_df['Close'].iloc[-1]
        ax1.annotate(f"${latest_price:.2f}", 
                     xy=(plot_df.index[-1], latest_price), 
                     xytext=(plot_df.index[-1], latest_price * 1.02),
                     arrowprops=dict(facecolor='black', shrink=0.05, width=1, headwidth=4),
                     fontweight='bold')

        # 2. RSI Panel
        ax2.plot(plot_df.index, plot_df['RSI_14'], label='RSI 14', color='#9467bd', linewidth=1.5)
        ax2.axhline(70, color='red', linestyle='--', alpha=0.5)
        ax2.axhline(30, color='green', linestyle='--', alpha=0.5)
        ax2.fill_between(plot_df.index, 30, 70, color='#9467bd', alpha=0.05)
        ax2.set_ylabel('RSI', fontsize=10)
        ax2.set_ylim(10, 90)
        ax2.grid(True, alpha=0.3)
        ax2.legend(loc='upper left')
        
        # 3. MACD Panel
        ax3.plot(plot_df.index, plot_df['MACD'], label='MACD', color='#17becf', linewidth=1.2)
        ax3.plot(plot_df.index, plot_df['MACD_Signal'], label='Signal', color='#d62728', linewidth=1.2)
        
        # MACD histogram colors (green for positive, red for negative)
        colors = ['#2ca02c' if val >= 0 else '#d62728' for val in plot_df['MACD_Hist']]
        ax3.bar(plot_df.index, plot_df['MACD_Hist'], label='Hist', color=colors, alpha=0.5, width=0.8)
        
        ax3.set_ylabel('MACD', fontsize=10)
        ax3.grid(True, alpha=0.3)
        ax3.legend(loc='upper left')

        # Formatting Date X Axis
        ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
        ax3.xaxis.set_major_locator(mdates.MonthLocator())
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        
        # Save figure
        fig.savefig(filename, dpi=150, bbox_inches='tight')
        plt.close(fig)
        
        return os.path.abspath(filename)
