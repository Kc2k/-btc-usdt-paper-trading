CLOUD PAPER TRADING LAB V2 — SETUP GUIDE
==========================================

WHAT THIS DOES
- Uses Binance PUBLIC market-data endpoints only.
- Scans BTCUSDT, ETHUSDT, BNBUSDT and SOLUSDT by default.
- A GitHub Actions cloud job runs on a 5-minute schedule (GitHub may delay scheduled runs).
- Stores virtual balance, paper positions and trade history in data/state.json.
- The dashboard reads that saved state.
- It does NOT connect to a Binance account and does NOT submit real orders.
- No API key is required.

IMPORTANT LIMITATIONS
- This is a scheduled cloud job, not a guaranteed always-on 5-second server.
- GitHub scheduled workflows can be delayed or paused by platform policies.
- It uses a simple educational EMA/RSI rule, not an AI prediction model.
- The simulator is simplified. Candle high/low checks can make stop/target ordering ambiguous if both occur within one candle.
- Do not use these results as financial advice or as proof of future profitability.

SETUP (phone or computer)
1. Sign in to GitHub and create a NEW repository.
2. For easiest free setup, choose Public repository.
3. Upload ALL files and folders from this project, keeping the folder structure:
   - index.html
   - worker.py
   - data/state.json
   - .github/workflows/monitor.yml
4. Open the repository's Actions tab.
5. If GitHub asks, enable workflows/actions.
6. Open "Cloud Paper Monitor" and press "Run workflow" once.
7. Wait until the run completes. It will create/update data/state.json.
8. To publish the dashboard: repository Settings -> Pages -> Build and deployment.
   Select "Deploy from a branch", choose "main" and "/ (root)", then Save.
9. Open the GitHub Pages URL shown there. The dashboard will refresh when you press "Refresh status".
   The workflow updates the stored snapshot about every 5 minutes.

OPTIONAL: CHANGE COINS
Open worker.py and edit the SYMBOLS line, or add a repository variable named SYMBOLS
under Settings -> Secrets and variables -> Actions -> Variables.
Example value: BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT

SAFETY
Never add a Binance API key. This project needs none.
Do not add withdrawal, trading, or account permissions anywhere.
All entries, exits, balances and PnL are virtual simulations only.
