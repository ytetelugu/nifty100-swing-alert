import os, json, sqlite3, secrets
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, request, jsonify, render_template, abort

BASE = Path(__file__).resolve().parent
DB_PATH = os.getenv("DATABASE_PATH", str(BASE / "alerts.db"))
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN", "CHANGE_ME_TO_A_LONG_RANDOM_SECRET")
PORT = int(os.getenv("PORT", "5000"))

app = Flask(__name__)

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            direction TEXT NOT NULL,
            price REAL,
            swing_level REAL,
            timeframe TEXT DEFAULT '5',
            event_time TEXT,
            received_at TEXT NOT NULL,
            message TEXT
        )
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_alerts_symbol ON alerts(symbol)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_alerts_received ON alerts(received_at)")

@app.get("/")
def dashboard():
    return render_template("index.html")

@app.get("/api/stocks")
def stocks():
    return jsonify(json.loads((BASE / "stocks.json").read_text(encoding="utf-8")))

@app.get("/api/alerts")
def alerts():
    limit = min(max(request.args.get("limit", 200, type=int), 1), 1000)
    direction = request.args.get("direction", "ALL").upper()
    symbol = request.args.get("symbol", "").upper().strip()
    query = "SELECT * FROM alerts WHERE 1=1"
    args = []
    if direction in ("BULLISH", "BEARISH"):
        query += " AND direction=?"; args.append(direction)
    if symbol:
        query += " AND symbol=?"; args.append(symbol)
    query += " ORDER BY id DESC LIMIT ?"; args.append(limit)
    with db() as con:
        rows = con.execute(query, args).fetchall()
    return jsonify([dict(r) for r in rows])

@app.get("/api/stats")
def stats():
    with db() as con:
        total = con.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
        bull = con.execute("SELECT COUNT(*) FROM alerts WHERE direction='BULLISH'").fetchone()[0]
        bear = con.execute("SELECT COUNT(*) FROM alerts WHERE direction='BEARISH'").fetchone()[0]
        today = con.execute("SELECT COUNT(*) FROM alerts WHERE date(received_at)=date('now','localtime')").fetchone()[0]
    return jsonify({"total": total, "bullish": bull, "bearish": bear, "today": today})

@app.post("/webhook/<token>")
def webhook(token):
    if not secrets.compare_digest(token, WEBHOOK_TOKEN):
        abort(403)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "Send a JSON object"}), 400

    symbol = str(data.get("symbol", data.get("ticker", ""))).upper().strip()
    direction = str(data.get("direction", "")).upper().strip()
    if not symbol or direction not in ("BULLISH", "BEARISH"):
        return jsonify({"ok": False, "error": "Required: symbol and direction (BULLISH or BEARISH)"}), 400

    def number_or_none(value):
        try: return float(value)
        except (TypeError, ValueError): return None

    price = number_or_none(data.get("price", data.get("close")))
    level = number_or_none(data.get("swing_level"))
    event_time = str(data.get("time", data.get("event_time", "")))[:80]
    timeframe = str(data.get("timeframe", data.get("interval", "5")))[:10]
    message = str(data.get("message", ""))[:500]
    received = datetime.now(timezone.utc).isoformat()

    with db() as con:
        cur = con.execute("""
          INSERT INTO alerts(symbol,direction,price,swing_level,timeframe,event_time,received_at,message)
          VALUES(?,?,?,?,?,?,?,?)
        """, (symbol, direction, price, level, timeframe, event_time, received, message))
        alert_id = cur.lastrowid
    return jsonify({"ok": True, "id": alert_id}), 201

@app.get("/health")
def health():
    return jsonify({"ok": True})

init_db()  # Also initialize when launched by Gunicorn.

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)
