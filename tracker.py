import time
import pandas as pd
import numpy as np
import os
from datetime import datetime
from plyer import notification
from api_client import get_btc_price, get_intermarket_data, get_btc_history
from virtual_trader import VirtualPortfolio
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.panel import Panel
from rich.layout import Layout
from rich import box
from pynput import keyboard

console = Console()

class MasterTradingStation:
    def __init__(self, interval_seconds=300):
        self.interval = interval_seconds
        self.last_btc_price = None
        self.last_dxy = None
        self.history = []
        self.portfolio = VirtualPortfolio()
        self.log_file = "signals_log.csv"
        
        # Market Stats
        self.atr = 0.0
        self.regime = "Initializing..."
        self.confidence_score = 50
        self.advice = "WAITING FOR DATA..."
        
        # User Interaction
        self.pending_action = None
        self.listener = keyboard.Listener(on_press=self.on_press)
        self.listener.start()
        
        self.init_log()

    def on_press(self, key):
        try:
            if hasattr(key, 'char'):
                if key.char == 'b': self.pending_action = "BUY"
                if key.char == 's': self.pending_action = "SELL"
        except Exception: pass

    def init_log(self):
        if not os.path.exists(self.log_file):
            df = pd.DataFrame(columns=["Timestamp", "Price", "DXY", "Regime", "Confidence"])
            df.to_csv(self.log_file, index=False)

    def calculate_indicators(self):
        hist = get_btc_history(period="30d", interval="1h")
        if hist is None or len(hist) < 20: return 0.0, "Unknown"
        
        high_low = hist['High'] - hist['Low']
        high_close = np.abs(hist['High'] - hist['Close'].shift())
        low_close = np.abs(hist['Low'] - hist['Close'].shift())
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = tr.rolling(window=14).mean().iloc[-1]
        
        sma20 = hist['Close'].rolling(window=20).mean()
        current_price = hist['Close'].iloc[-1]
        last_sma = sma20.iloc[-1]
        
        if abs(current_price - last_sma) / last_sma > 0.02:
            regime = "📈 Trending" if current_price > last_sma else "📉 Trending"
        else:
            regime = "↔️ Ranging"
        return atr, regime

    def get_master_advice(self, btc_chg, dxy_chg):
        if self.confidence_score >= 80:
            if btc_chg > 0: return "🚀 JUMP IN (High Confidence Move)"
            return "📉 SELL IMMEDIATELY (Institutional Sell-off)"
        if self.confidence_score <= 30:
            return "🛑 STAY PUT (Fakeout Detected / High Risk)"
        if "Ranging" in self.regime:
            return "⚖️ STAY PUT (No clear trend, wait for extreme)"
        return "⏳ WAIT (Monitoring Confluence)"

    def update_market_data(self):
        current_btc = get_btc_price()
        intermarket = get_intermarket_data()
        if current_btc is None or intermarket['DXY'] is None: return False

        self.atr, self.regime = self.calculate_indicators()
        btc_chg = ((current_btc - self.last_btc_price)/self.last_btc_price*100) if self.last_btc_price else 0
        dxy_chg = ((intermarket['DXY'] - self.last_dxy)/self.last_dxy*100) if self.last_dxy else 0
        
        score = 50
        if btc_chg > 0 and dxy_chg < 0: score += 20
        if btc_chg < 0 and dxy_chg > 0: score += 20
        if btc_chg > 0 and dxy_chg > 0: score -= 30
        if btc_chg < 0 and dxy_chg < 0: score -= 30
        self.confidence_score = max(0, min(100, score))
        self.advice = self.get_master_advice(btc_chg, dxy_chg)

        entry = {"Timestamp": datetime.now().strftime("%H:%M:%S"), "Price": current_btc, 
                 "DXY": intermarket['DXY'], "Score": self.confidence_score, "Advice": self.advice}
        self.history.insert(0, entry)
        self.history = self.history[:10]
        self.last_btc_price = current_btc
        self.last_dxy = intermarket['DXY']
        return True

    def process_trading_input(self):
        if self.pending_action and self.last_btc_price:
            if self.pending_action == "BUY":
                self.portfolio.execute_trade("BUY", self.last_btc_price, self.portfolio.data["cash"])
            elif self.pending_action == "SELL":
                self.portfolio.execute_trade("SELL", self.last_btc_price, 0)
            self.pending_action = None
            return True
        return False

    def generate_ui(self):
        stats = self.portfolio.get_summary(self.last_btc_price or 0)
        
        # Portfolio Panel
        port_table = Table.grid(expand=True)
        port_table.add_column(); port_table.add_column(justify="right")
        pnl_color = "green" if stats['pnl'] >= 0 else "red"
        port_table.add_row(
            f"[bold]Cash:[/bold] ${stats['cash']:,.2f} | [bold]BTC:[/bold] {stats['holdings']:.6f}",
            f"[bold]Total Value:[/bold] ${stats['total_value']:,.2f} ([{pnl_color}]{stats['pnl_pct']:+.2f}%[/{pnl_color}])"
        )

        # Market & Advice Panel
        advice_color = "green" if "JUMP IN" in self.advice else "red" if "SELL" in self.advice else "yellow"
        market_panel = f"[bold cyan]BTC:[/bold cyan] ${self.last_btc_price or 0:,.2f} | [bold yellow]ATR:[/bold yellow] ${self.atr:,.0f} | [bold]Regime:[/bold] {self.regime}\n"
        market_panel += f"ADVICE: [{advice_color}][bold]{self.advice}[/bold][/{advice_color}]"

        # Log Table
        table = Table(box=box.SIMPLE, expand=True)
        table.add_column("Time"); table.add_column("Price", justify="right")
        table.add_column("Conf Score", justify="center"); table.add_column("Market Advice")
        for h in self.history:
            s_color = "green" if h['Score'] >= 70 else "red" if h['Score'] <= 30 else "yellow"
            table.add_row(h['Timestamp'], f"${h['Price']:,.2f}", f"[{s_color}]{h['Score']}%[/{s_color}]", h['Advice'])

        layout = Layout()
        layout.split_column(
            Layout(Panel(port_table, title="[bold white]Virtual Portfolio (Virtual $10,000)[/bold white]", border_style="green"), size=3),
            Layout(Panel(market_panel, title="[bold white]Master Decision Engine[/bold white]", border_style="blue"), size=4),
            Layout(Panel(table, title="[bold white]History & Analysis Log[/bold white]", border_style="bright_black")),
            Layout(Panel("Press [bold]'b'[/bold] to Buy All BTC | Press [bold]'s'[/bold] to Sell All BTC", border_style="dim"), size=3)
        )
        return layout

    def run(self):
        console.clear()
        last_update = 0
        with Live(self.generate_ui(), refresh_per_second=1, screen=True) as live:
            while True:
                current_time = time.time()
                
                # 1. Update Market Data every 'interval' seconds
                if current_time - last_update >= self.interval:
                    if self.update_market_data():
                        last_update = current_time
                        live.update(self.generate_ui())
                
                # 2. Process Trading Input immediately
                if self.process_trading_input():
                    live.update(self.generate_ui())
                
                time.sleep(0.1)

if __name__ == "__main__":
    tracker = MasterTradingStation(interval_seconds=300)
    try:
        tracker.run()
    except KeyboardInterrupt: pass
