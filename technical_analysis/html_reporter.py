import os

def generate_html_report(summary: dict, chart_filename: str) -> str:
    ticker = summary['ticker']
    output_path = os.path.join("output", f"{ticker}.html")
    chart_basename = os.path.basename(chart_filename)
    
    # Map status to color
    def get_color(status):
        if "Bullish" in status or "Oversold" in status or "Overextended Low" in status or "BUY" in status:
            return "#4caf50" # Green
        elif "Bearish" in status or "Overbought" in status or "Overextended High" in status or "SELL" in status:
            return "#f44336" # Red
        else:
            return "#ffeb3b" # Yellow
            
    recommendation_color = get_color(summary['recommendation'])
    
    signals_html = ""
    for sig in summary['signals']:
        color = get_color(sig['status'])
        signals_html += f"""
        <div class="signal-card">
            <div class="signal-header">
                <h3>{sig['indicator']}</h3>
                <span class="badge" style="background-color: {color}22; color: {color}; border: 1px solid {color}55;">{sig['status']}</span>
            </div>
            <p>{sig['details']}</p>
        </div>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{ticker} Technical Analysis</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #0f172a;
            --card-bg: rgba(30, 41, 59, 0.7);
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --accent: #38bdf8;
            --border: rgba(255, 255, 255, 0.1);
        }}
        body {{
            font-family: 'Inter', sans-serif;
            background-color: var(--bg-color);
            color: var(--text-main);
            margin: 0;
            padding: 2rem;
            display: flex;
            justify-content: center;
        }}
        .container {{
            max-width: 1200px;
            width: 100%;
        }}
        header {{
            text-align: center;
            margin-bottom: 2rem;
        }}
        h1 {{
            font-size: 2.5rem;
            margin-bottom: 0.5rem;
            background: linear-gradient(to right, #38bdf8, #818cf8);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .date {{
            color: var(--text-muted);
            font-size: 1rem;
        }}
        .dashboard {{
            display: grid;
            grid-template-columns: 1fr 2fr;
            gap: 2rem;
        }}
        .panel {{
            background: var(--card-bg);
            backdrop-filter: blur(10px);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.5rem;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
        }}
        .price-info {{
            text-align: center;
            margin-bottom: 2rem;
            padding-bottom: 2rem;
            border-bottom: 1px solid var(--border);
        }}
        .price {{
            font-size: 3rem;
            font-weight: 700;
            margin: 0;
        }}
        .change {{
            font-size: 1.25rem;
            font-weight: 600;
        }}
        .change.positive {{ color: #4caf50; }}
        .change.negative {{ color: #f44336; }}
        .recommendation-box {{
            text-align: center;
            margin-top: 1rem;
        }}
        .rec-label {{
            color: var(--text-muted);
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 0.5rem;
        }}
        .rec-value {{
            font-size: 2rem;
            font-weight: 700;
            color: {recommendation_color};
            text-shadow: 0 0 10px {recommendation_color}55;
        }}
        .chart-container {{
            display: flex;
            align-items: center;
            justify-content: center;
            background-color: white; /* Charts look better on white background as they use agg backend */
            padding: 1rem;
        }}
        .chart-container img {{
            width: 100%;
            height: auto;
            border-radius: 8px;
        }}
        .signals-grid {{
            display: grid;
            grid-template-columns: 1fr;
            gap: 1rem;
            margin-top: 2rem;
        }}
        .signal-card {{
            background: rgba(15, 23, 42, 0.5);
            border-radius: 8px;
            padding: 1rem;
            border: 1px solid var(--border);
        }}
        .signal-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 0.5rem;
        }}
        .signal-header h3 {{
            margin: 0;
            font-size: 1.1rem;
            color: var(--accent);
        }}
        .badge {{
            padding: 0.25rem 0.75rem;
            border-radius: 99px;
            font-size: 0.8rem;
            font-weight: 600;
        }}
        .signal-card p {{
            margin: 0;
            color: var(--text-muted);
            font-size: 0.95rem;
        }}
        @media (max-width: 768px) {{
            .dashboard {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>{ticker} Technical Analysis</h1>
            <div class="date">Report generated on {summary['date']}</div>
        </header>
        
        <div class="dashboard">
            <div class="left-col">
                <div class="panel">
                    <div class="price-info">
                        <p class="price">${summary['latest_price']:.2f}</p>
                        <p class="change {'positive' if summary['price_change'] >= 0 else 'negative'}">
                            {'+' if summary['price_change'] >= 0 else ''}${summary['price_change']:.2f} 
                            ({'+' if summary['pct_change'] >= 0 else ''}{summary['pct_change']:.2f}%)
                        </p>
                    </div>
                    <div class="recommendation-box">
                        <div class="rec-label">Consensus Recommendation</div>
                        <div class="rec-value">{summary['recommendation']}</div>
                    </div>
                </div>
                
                <div class="signals-grid">
                    {signals_html}
                </div>
            </div>
            
            <div class="right-col">
                <div class="panel chart-container">
                    <img src="{chart_basename}" alt="{ticker} Technical Chart">
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    return output_path
