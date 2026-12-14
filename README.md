# NIFTY 100 Swing Breakout Alert Website

A small Flask + SQLite webhook receiver and browser dashboard for TradingView alerts.

## What it does
- Receives JSON POST requests at `/webhook/<WEBHOOK_TOKEN>`.
- Saves bullish and bearish 5-minute breakout alerts in SQLite.
- Shows recent and historical alerts in a responsive dashboard.
- Filters by direction and symbol; refreshes automatically every 5 seconds.
- Includes an editable `stocks.json` watchlist starter. Check it against the latest official NIFTY 100 constituent file before live use.

## Run locally
Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

Set a long secret token before starting:

```bash
# macOS/Linux
export WEBHOOK_TOKEN="replace-with-a-long-random-secret"
python app.py
```

```powershell
# Windows PowerShell
$env:WEBHOOK_TOKEN="replace-with-a-long-random-secret"
python app.py
```

Open `http://127.0.0.1:5000`.

## Deploy
Deploy this folder to a Python web host that supports Flask/Gunicorn and persistent disk.
Set environment variables:
- `WEBHOOK_TOKEN`: a long random secret.
- `DATABASE_PATH`: optional path on persistent storage (otherwise `alerts.db` beside app.py).

Start command:
```bash
gunicorn app:app
```
The host must provide a stable HTTPS URL. Do not use the local `127.0.0.1` address as a TradingView webhook URL. If the host has ephemeral storage, configure a persistent disk for `alerts.db`.

## TradingView webhook setup
After deployment, create two TradingView alerts from your Pine Script:
- Bullish Swing Breakout
- Bearish Swing Breakout

Webhook URL:
```text
https://YOUR-DOMAIN.example/webhook/YOUR_WEBHOOK_TOKEN
```

Enable **Webhook URL** in the TradingView alert dialog. Use the matching JSON message below.

Bullish message:
```json
{
  "symbol": "{{ticker}}",
  "direction": "BULLISH",
  "price": "{{close}}",
  "timeframe": "{{interval}}",
  "time": "{{time}}",
  "message": "60-minute swing high breakout"
}
```

Bearish message:
```json
{
  "symbol": "{{ticker}}",
  "direction": "BEARISH",
  "price": "{{close}}",
  "timeframe": "{{interval}}",
  "time": "{{time}}",
  "message": "60-minute swing low breakout"
}
```

The app accepts valid JSON only. TradingView substitutes placeholders when the alert fires.
For the existing Pine Script, use the two alert conditions named `Bullish Swing Breakout` and `Bearish Swing Breakout`. Keep the alert running on a 5-minute chart. The webhook app stores alerts; it does not calculate market data or create TradingView alerts for you.

## Security / operations
- Change the default token. Never deploy with `CHANGE_ME_TO_A_LONG_RANDOM_SECRET`.
- Keep the webhook URL private; the token is part of the URL.
- Use HTTPS.
- Back up `alerts.db` if you need long-term records.
- The dashboard is read-only; webhook access is token-protected.
- This is a starter implementation, not a broker/exchange execution system.
