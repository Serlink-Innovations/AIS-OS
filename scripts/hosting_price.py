"""Check the ERPNext cloud hosting price against current server cost and USD/TTD rate.

Usage: python scripts/hosting_price.py [--server-usd 55] [--clients 2]
Reads references/hosting-costs.json. Fetches a live USD->TTD rate, falls back to the file.
Prints cost, margin, and whether the client price still clears the minimum margin.
"""
import argparse, json, math, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "references" / "hosting-costs.json").read_text())

ap = argparse.ArgumentParser()
ap.add_argument("--server-usd", type=float, help="Monthly server cost in USD (default: high end from config)")
ap.add_argument("--clients", type=int, default=cfg["clients_per_server"], help="Clients sharing the server")
ap.add_argument("--price", type=float, default=cfg["client_price_ttd_per_month"], help="Client price, TTD/month")
a = ap.parse_args()

try:
    with urllib.request.urlopen("https://open.er-api.com/v6/latest/USD", timeout=10) as r:
        rate, src = json.load(r)["rates"]["TTD"], "live"
except Exception:
    rate, src = cfg["fallback_usd_to_ttd"], "fallback"

rate_used = rate * (1 + cfg["fx_buffer_pct"] / 100)
usd = a.server_usd if a.server_usd is not None else cfg["server_usd_per_month"]["high"]
cost = usd * rate_used / a.clients
margin = a.price - cost
margin_pct = margin / a.price * 100
floor = cfg["min_margin_pct"]
step = cfg["round_price_to_ttd"]
suggested = math.ceil(cost / (1 - floor / 100) / step) * step

print(f"USD->TTD: {rate:.4f} ({src}), with {cfg['fx_buffer_pct']}% buffer: {rate_used:.4f}")
print(f"Server: USD {usd:.2f}/month, shared by {a.clients} client(s)")
print(f"Cost per client: TTD {cost:,.2f}/month")
print(f"Client price: TTD {a.price:,.0f}/month (TTD {a.price*12:,.0f}/year)")
print(f"Margin: TTD {margin:,.2f}/month ({margin_pct:.1f}%), floor {floor}%")
if margin_pct >= floor:
    print("OK: current price clears the margin floor.")
else:
    print(f"REVIEW: below floor. Minimum price that clears it: TTD {suggested:,}/month.")
