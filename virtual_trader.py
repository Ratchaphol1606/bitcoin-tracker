import json
import os
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

from datetime import datetime

class VirtualPortfolio:
    def __init__(self, initial_balance=10000.0):
        self.filename = "virtual_portfolio.json"
        self.data = self.load_data(initial_balance)

    def load_data(self, initial_balance):
        if os.path.exists(self.filename):
            with open(self.filename, 'r') as f:
                return json.load(f)
        return {
            "cash": initial_balance,
            "btc_holdings": 0.0,
            "total_invested": 0.0,
            "trades": []
        }

    def save_data(self):
        with open(self.filename, 'w') as f:
            json.dump(self.data, f, indent=4)

    def execute_trade(self, side, price, amount_usd):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if side == "BUY":
            if amount_usd > self.data["cash"]:
                return False, "Insufficient cash."
            
            btc_bought = amount_usd / price
            self.data["cash"] -= amount_usd
            self.data["btc_holdings"] += btc_bought
            self.data["total_invested"] += amount_usd
            self.data["trades"].append({
                "time": timestamp,
                "side": "BUY",
                "price": price,
                "amount": amount_usd,
                "btc": btc_bought
            })
            self.save_data()
            return True, f"Bought {btc_bought:.6f} BTC"

        elif side == "SELL":
            if self.data["btc_holdings"] <= 0:
                return False, "No BTC to sell."
            
            btc_to_sell = self.data["btc_holdings"]
            cash_received = btc_to_sell * price
            self.data["cash"] += cash_received
            self.data["btc_holdings"] = 0.0
            self.data["total_invested"] = 0.0
            self.data["trades"].append({
                "time": timestamp,
                "side": "SELL",
                "price": price,
                "received": cash_received
            })
            self.save_data()
            return True, f"Sold all BTC for ${cash_received:,.2f}"

    def get_summary(self, current_price):
        current_value = self.data["cash"] + (self.data["btc_holdings"] * current_price)
        pnl = current_value - 10000.0 # Assuming 10k start
        pnl_pct = (pnl / 10000.0) * 100
        return {
            "cash": self.data["cash"],
            "holdings": self.data["btc_holdings"],
            "total_value": current_value,
            "pnl": pnl,
            "pnl_pct": pnl_pct
        }
