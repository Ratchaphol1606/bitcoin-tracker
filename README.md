# Master BTC Price Tracker & Market Analysis

A professional-grade CLI tool that monitors Bitcoin prices through the lens of institutional intermarket analysis.

## Features
- **Intermarket Confluence:** Monitors **DXY** (Dollar Index) and **US10Y** (Treasury Yields) in real-time.
- **Fakeout Detection:** Automatically flags potential "fake" moves based on DXY divergence (from the *Master's Journal*).
- **Volatility Engine:** Calculates a 14-period **ATR** (Average True Range) to provide context for price moves.
- **Smart Alerts:** Desktop notifications for major moves with added confluence status.
- **Pro Dashboard:** A multi-panel `rich` terminal UI showing market pulse, execution logs, and volatility.

## How to Run
1. Navigate to the `bitcoin-tracker` folder.
2. Run the startup script:
   ```bash
   .\run_tracker.bat
   ```

## Trading Logic Applied
- **Inverse Correlation:** BTC is generally inverse to the US Dollar.
- **Healthy Move:** BTC Up + DXY Down.
- **Fakeout Warning:** BTC Up + DXY Up (Institutional liquidity hunt).
