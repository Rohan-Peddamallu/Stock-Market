import pytest
import pandas as pd
import numpy as np
from technical_analysis.indicators import (
    calculate_sma,
    calculate_ema,
    calculate_rsi,
    calculate_macd,
    calculate_bollinger_bands,
    calculate_atr
)

@pytest.fixture
def sample_data():
    """Generates basic dummy stock data for testing."""
    dates = pd.date_range(start="2026-01-01", periods=50, freq="D")
    data = {
        'Close': [10.0] * 50,  # Constant price
        'High': [12.0] * 50,
        'Low': [8.0] * 50,
        'Open': [10.0] * 50
    }
    return pd.DataFrame(data, index=dates)

def test_calculate_sma_constant(sample_data):
    # For constant values, SMA should be that constant
    sma = calculate_sma(sample_data, window=5)
    assert len(sma) == 50
    # The first (window-1) values are NaN
    assert pd.isna(sma.iloc[0])
    assert pd.isna(sma.iloc[3])
    # The rest should be 10.0
    assert sma.iloc[4] == 10.0
    assert sma.iloc[-1] == 10.0

def test_calculate_sma_values():
    # Test with rising values
    df = pd.DataFrame({'Close': [1.0, 2.0, 3.0, 4.0, 5.0]})
    sma = calculate_sma(df, window=3)
    # index 0: NaN, index 1: NaN, index 2: (1+2+3)/3 = 2.0
    assert pd.isna(sma.iloc[0])
    assert pd.isna(sma.iloc[1])
    assert sma.iloc[2] == 2.0
    # index 3: (2+3+4)/3 = 3.0
    assert sma.iloc[3] == 3.0
    # index 4: (3+4+5)/3 = 4.0
    assert sma.iloc[4] == 4.0

def test_calculate_ema_constant(sample_data):
    ema = calculate_ema(sample_data, window=5)
    assert len(ema) == 50
    # For constant values, EMA should also be that constant
    # (Note: EMA starts with the first value, so it shouldn't have NaNs unless input is NaN)
    assert ema.iloc[0] == 10.0
    assert ema.iloc[-1] == 10.0

def test_calculate_rsi_always_up():
    # Price always goes up, RSI should approach 100
    prices = [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0]
    df = pd.DataFrame({'Close': prices})
    rsi = calculate_rsi(df, window=5)
    
    # RSI for a window=5 should be high after 5 periods
    assert not pd.isna(rsi.iloc[5])
    assert rsi.iloc[-1] > 95.0

def test_calculate_rsi_always_down():
    # Price always goes down, RSI should approach 0
    prices = [100.0, 95.0, 90.0, 85.0, 80.0, 75.0, 70.0, 65.0, 60.0, 55.0, 50.0, 45.0, 40.0, 35.0, 30.0]
    df = pd.DataFrame({'Close': prices})
    rsi = calculate_rsi(df, window=5)
    
    assert not pd.isna(rsi.iloc[5])
    assert rsi.iloc[-1] < 5.0

def test_calculate_macd(sample_data):
    # With constant price, fast and slow EMAs are identical (10.0)
    # MACD line = 10.0 - 10.0 = 0.0
    # Signal line = 0.0
    # Hist = 0.0
    macd = calculate_macd(sample_data, fast_period=12, slow_period=26, signal_period=9)
    assert 'MACD' in macd.columns
    assert 'MACD_Signal' in macd.columns
    assert 'MACD_Hist' in macd.columns
    
    # Values should all be 0.0 (or extremely close due to floating point)
    assert abs(macd['MACD'].iloc[-1]) < 1e-9
    assert abs(macd['MACD_Signal'].iloc[-1]) < 1e-9
    assert abs(macd['MACD_Hist'].iloc[-1]) < 1e-9

def test_calculate_bollinger_bands(sample_data):
    bb = calculate_bollinger_bands(sample_data, window=10, num_std=2.0)
    assert 'BB_Upper' in bb.columns
    assert 'BB_Middle' in bb.columns
    assert 'BB_Lower' in bb.columns
    
    # Standard deviation of constant data is 0
    # So BB_Upper = BB_Middle = BB_Lower = 10.0
    assert bb['BB_Middle'].iloc[-1] == 10.0
    assert bb['BB_Upper'].iloc[-1] == 10.0
    assert bb['BB_Lower'].iloc[-1] == 10.0

def test_calculate_atr_constant(sample_data):
    # High is 12, Low is 8, Close is 10. Prev close is 10.
    # TR = max(12-8, |12-10|, |8-10|) = max(4, 2, 2) = 4.
    # Since TR is constantly 4, ATR should be 4.
    atr = calculate_atr(sample_data, window=5)
    assert not pd.isna(atr.iloc[5])
    assert abs(atr.iloc[-1] - 4.0) < 1e-9

def test_missing_columns():
    df = pd.DataFrame({'Open': [10.0, 11.0]})
    with pytest.raises(ValueError):
        calculate_sma(df, column='Close')
    with pytest.raises(ValueError):
        calculate_atr(df)
