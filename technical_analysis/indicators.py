import pandas as pd
import numpy as np

def calculate_sma(df: pd.DataFrame, window: int = 20, column: str = 'Close') -> pd.Series:
    """
    Calculate Simple Moving Average (SMA).
    """
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found in DataFrame.")
    return df[column].rolling(window=window).mean()

def calculate_ema(df: pd.DataFrame, window: int = 20, column: str = 'Close') -> pd.Series:
    """
    Calculate Exponential Moving Average (EMA).
    """
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found in DataFrame.")
    return df[column].ewm(span=window, adjust=False).mean()

def calculate_rsi(df: pd.DataFrame, window: int = 14, column: str = 'Close') -> pd.Series:
    """
    Calculate Relative Strength Index (RSI) using Welles Wilder's smoothing technique.
    """
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found in DataFrame.")
    
    delta = df[column].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    
    # Welles Wilder smoothing uses alpha = 1 / window
    avg_gain = gain.ewm(alpha=1/window, min_periods=window, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/window, min_periods=window, adjust=False).mean()
    
    # Avoid division by zero
    rs = np.where(
        avg_loss == 0,
        np.where(avg_gain == 0, 0.0, np.inf),
        avg_gain / avg_loss
    )
    
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return pd.Series(rsi, index=df.index, name=f'RSI_{window}')

def calculate_macd(
    df: pd.DataFrame, 
    fast_period: int = 12, 
    slow_period: int = 26, 
    signal_period: int = 9, 
    column: str = 'Close'
) -> pd.DataFrame:
    """
    Calculate Moving Average Convergence Divergence (MACD).
    Returns a DataFrame with MACD, MACD_Signal, and MACD_Hist.
    """
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found in DataFrame.")
        
    ema_fast = calculate_ema(df, window=fast_period, column=column)
    ema_slow = calculate_ema(df, window=slow_period, column=column)
    
    macd = ema_fast - ema_slow
    # MACD Signal is the EMA of the MACD line
    macd_signal = macd.ewm(span=signal_period, adjust=False).mean()
    macd_hist = macd - macd_signal
    
    return pd.DataFrame({
        'MACD': macd,
        'MACD_Signal': macd_signal,
        'MACD_Hist': macd_hist
    }, index=df.index)

def calculate_bollinger_bands(
    df: pd.DataFrame, 
    window: int = 20, 
    num_std: float = 2.0, 
    column: str = 'Close'
) -> pd.DataFrame:
    """
    Calculate Bollinger Bands (Upper, Middle, Lower).
    """
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found in DataFrame.")
        
    middle_band = calculate_sma(df, window=window, column=column)
    rolling_std = df[column].rolling(window=window).std()
    
    upper_band = middle_band + (num_std * rolling_std)
    lower_band = middle_band - (num_std * rolling_std)
    
    return pd.DataFrame({
        'BB_Upper': upper_band,
        'BB_Middle': middle_band,
        'BB_Lower': lower_band
    }, index=df.index)

def calculate_atr(df: pd.DataFrame, window: int = 14) -> pd.Series:
    """
    Calculate Average True Range (ATR).
    """
    required_cols = ['High', 'Low', 'Close']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Column '{col}' required for ATR calculation.")
            
    high = df['High']
    low = df['Low']
    close_prev = df['Close'].shift(1)
    
    tr1 = high - low
    tr2 = (high - close_prev).abs()
    tr3 = (low - close_prev).abs()
    
    # True Range is the maximum of the three values
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    
    # Welles Wilder smoothing
    atr = tr.ewm(alpha=1/window, min_periods=window, adjust=False).mean()
    return pd.Series(atr, index=df.index, name=f'ATR_{window}')
