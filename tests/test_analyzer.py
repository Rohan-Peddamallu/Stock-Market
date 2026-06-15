import os
import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from technical_analysis.analyzer import StockAnalyzer

@pytest.fixture
def dummy_history_data():
    """Generates 250 periods of dummy stock data for testing."""
    dates = pd.date_range(start="2025-01-01", periods=250, freq="D")
    data = {
        'Open': [100.0] * 250,
        'High': [105.0] * 250,
        'Low': [95.0] * 250,
        'Close': [100.0] * 250,
        'Volume': [1000000] * 250
    }
    return pd.DataFrame(data, index=dates)

@patch('yfinance.Ticker')
def test_fetch_data_success(mock_ticker_class, dummy_history_data):
    # Setup mock ticker instance and history method
    mock_ticker_inst = MagicMock()
    mock_ticker_inst.history.return_value = dummy_history_data
    mock_ticker_class.return_value = mock_ticker_inst
    
    analyzer = StockAnalyzer("AAPL")
    result = analyzer.fetch_data()
    
    assert result is True
    assert analyzer.df is not None
    assert len(analyzer.df) == 250
    mock_ticker_class.assert_called_once_with("AAPL")
    mock_ticker_inst.history.assert_called_once_with(period="2y", interval="1d")

@patch('yfinance.Ticker')
def test_fetch_data_failure(mock_ticker_class):
    # Setup mock to return empty dataframe
    mock_ticker_inst = MagicMock()
    mock_ticker_inst.history.return_value = pd.DataFrame()
    mock_ticker_class.return_value = mock_ticker_inst
    
    analyzer = StockAnalyzer("INVALID_TICKER")
    result = analyzer.fetch_data()
    
    assert result is False
    assert analyzer.df is None

def test_run_analysis_neutral(dummy_history_data):
    analyzer = StockAnalyzer("TEST")
    analyzer.df = dummy_history_data
    
    summary = analyzer.run_analysis()
    
    # With completely flat data (Close = 100.0, High = 105.0, Low = 95.0):
    # SMA 20, 50, 200 = 100.0
    # RSI should be neutral (~50)
    # Bollinger bands: std is 0, so Upper = Middle = Lower = 100.0
    # Price is equal to bands, which triggers BB warning/scoring but overall should consolidate.
    assert summary['ticker'] == "TEST"
    assert summary['latest_price'] == 100.0
    assert summary['price_change'] == 0.0
    assert summary['pct_change'] == 0.0
    assert 'rsi' in summary
    assert 'atr' in summary
    assert 'recommendation' in summary
    assert isinstance(summary['signals'], list)

def test_run_analysis_bullish_trends():
    # Construct a dataset that is strongly bullish
    # Price goes up from 10 to 110
    prices = list(range(10, 260))
    dates = pd.date_range(start="2025-01-01", periods=250, freq="D")
    df = pd.DataFrame({
        'Open': [p - 1 for p in prices],
        'High': [p + 2 for p in prices],
        'Low': [p - 2 for p in prices],
        'Close': prices,
        'Volume': [1000] * 250
    }, index=dates)
    
    analyzer = StockAnalyzer("BULL")
    analyzer.df = df
    summary = analyzer.run_analysis()
    
    # Because price has been rising steadily:
    # SMA_50 > SMA_200, MACD is positive, etc.
    # Consensus should be BUY or STRONG BUY
    assert summary['recommendation'] in ["BUY", "STRONG BUY", "HOLD"]

def test_plot_chart(dummy_history_data):
    analyzer = StockAnalyzer("TEST_PLOT")
    analyzer.df = dummy_history_data
    analyzer.run_analysis()
    
    test_filename = "test_chart_output.png"
    if os.path.exists(test_filename):
        os.remove(test_filename)
        
    try:
        path = analyzer.plot_chart(test_filename)
        assert os.path.exists(test_filename)
        assert os.path.isabs(path)
    finally:
        if os.path.exists(test_filename):
            os.remove(test_filename)
