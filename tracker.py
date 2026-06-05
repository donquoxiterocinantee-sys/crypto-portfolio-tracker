#!/usr/bin/env python3
"""Crypto Portfolio Tracker - Multi-chain cryptocurrency portfolio monitor."""

import argparse
import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pathlib import Path
import csv
import sys

import requests


COINGECKO_BASE = "https://api.coingecko.com/api/v3"

CHAIN_TOKEN_MAP = {
    "ethereum": {"native": "ethereum", "symbol": "ETH", "explorer": "https://api.etherscan.io/api"},
    "bitcoin": {"native": "bitcoin", "symbol": "BTC", "explorer": "https://blockchain.info"},
    "solana": {"native": "solana", "symbol": "SOL", "explorer": "https://api.solscan.io"},
    "polygon": {"native": "matic-network", "symbol": "MATIC", "explorer": "https://api.polygonscan.com/api"},
    "bsc": {"native": "binancecoin", "symbol": "BNB", "explorer": "https://api.bscscan.com/api"},
}


@dataclass
class TokenHolding:
    symbol: str
    chain: str
    balance: float
    price_usd: float = 0.0
    value_usd: float = 0.0
    change_24h: float = 0.0
    cost_basis: float = 0.0

    def update_value(self):
        self.value_usd = self.balance * self.price_usd


@dataclass
class Portfolio:
    holdings: List[TokenHolding] = field(default_factory=list)
    total_value: float = 0.0
    total_change_24h: float = 0.0
    last_updated: str = ""

    def calculate_totals(self):
        self.total_value = sum(h.value_usd for h in self.holdings)
        weighted_change = sum(h.value_usd * h.change_24h for h in self.holdings)
        self.total_change_24h = weighted_change / self.total_value if self.total_value > 0 else 0
        self.last_updated = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")


class PriceProvider:
    """Fetches prices from CoinGecko API."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.session = requests.Session()
        if api_key:
            self.session.headers["x-cg-demo-api-key"] = api_key

    def get_prices(self, coin_ids: List[str], vs_currency: str = "usd") -> Dict:
        """Fetch current prices and 24h change for given coin IDs."""
        ids_str = ",".join(coin_ids)
        url = f"{COINGECKO_BASE}/simple/price"
        params = {
            "ids": ids_str,
            "vs_currencies": vs_currency,
            "include_24hr_change": "true"
        }
        try:
            resp = self.session.get(url, params=params, timeout=10)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            print(f"Warning: Failed to fetch prices: {e}")
            return {}

    def get_historical_price(self, coin_id: str, days: int = 30) -> List[Dict]:
        """Fetch historical price data."""
        url = f"{COINGECKO_BASE}/coins/{coin_id}/market_chart"
        params = {"vs_currency": "usd", "days": days}
        try:
            resp = self.session.get(url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            return [{"timestamp": p[0], "price": p[1]} for p in data.get("prices", [])]
        except requests.RequestException:
            return []


class PortfolioTracker:
    """Main portfolio tracking engine."""

    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.price_provider = PriceProvider(self.config.get("coingecko_api_key"))
        self.portfolio = Portfolio()

    def _load_config(self, path: str) -> dict:
        config_file = Path(path)
        if config_file.exists():
            with open(config_file) as f:
                return json.load(f)
        return {"wallets": {}, "currency": "USD"}

    def load_holdings(self, holdings_file: str = "holdings.json") -> List[TokenHolding]:
        """Load holdings from a local JSON file."""
        path = Path(holdings_file)
        if not path.exists():
            return self._get_demo_holdings()
        with open(path) as f:
            data = json.load(f)
        return [TokenHolding(**h) for h in data.get("holdings", [])]

    def _get_demo_holdings(self) -> List[TokenHolding]:
        """Return demo holdings for testing."""
        return [
            TokenHolding(symbol="ETH", chain="ethereum", balance=12.5),
            TokenHolding(symbol="USDC", chain="ethereum", balance=5000.0),
            TokenHolding(symbol="UNI", chain="ethereum", balance=250.0),
            TokenHolding(symbol="BTC", chain="bitcoin", balance=0.75),
            TokenHolding(symbol="SOL", chain="solana", balance=100.0),
        ]

    def update_prices(self, holdings: List[TokenHolding]) -> List[TokenHolding]:
        """Update prices for all holdings."""
        symbol_to_id = {
            "ETH": "ethereum", "BTC": "bitcoin", "SOL": "solana",
            "USDC": "usd-coin", "USDT": "tether", "UNI": "uniswap",
            "MATIC": "matic-network", "BNB": "binancecoin", "AVAX": "avalanche-2",
            "LINK": "chainlink", "AAVE": "aave", "CRV": "curve-dao-token",
        }
        coin_ids = list(set(symbol_to_id.get(h.symbol, h.symbol.lower()) for h in holdings))
        prices = self.price_provider.get_prices(coin_ids)

        for h in holdings:
            coin_id = symbol_to_id.get(h.symbol, h.symbol.lower())
            if coin_id in prices:
                h.price_usd = prices[coin_id].get("usd", 0)
                h.change_24h = prices[coin_id].get("usd_24h_change", 0) or 0
            h.update_value()
        return holdings

    def build_portfolio(self, holdings: List[TokenHolding]) -> Portfolio:
        """Build portfolio from holdings."""
        self.portfolio = Portfolio(holdings=holdings)
        self.portfolio.calculate_totals()
        return self.portfolio

    def get_allocation(self) -> Dict[str, float]:
        """Calculate percentage allocation by asset."""
        if self.portfolio.total_value == 0:
            return {}
        return {
            h.symbol: round((h.value_usd / self.portfolio.total_value) * 100, 2)
            for h in sorted(self.portfolio.holdings, key=lambda x: x.value_usd, reverse=True)
        }

    def export_csv(self, output_path: str):
        """Export portfolio to CSV."""
        with open(output_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Symbol", "Chain", "Balance", "Price (USD)", "Value (USD)", "24h Change %"])
            for h in self.portfolio.holdings:
                writer.writerow([h.symbol, h.chain, h.balance, h.price_usd, h.value_usd, f"{h.change_24h:.2f}%"])
            writer.writerow([])
            writer.writerow(["TOTAL", "", "", "", self.portfolio.total_value, f"{self.portfolio.total_change_24h:.2f}%"])
        print(f"Portfolio exported to {output_path}")

    def print_portfolio(self):
        """Pretty print portfolio summary."""
        p = self.portfolio
        print("\n" + "═" * 56)
        print("  Crypto Portfolio Summary")
        print(f"  Updated: {p.last_updated}")
        print("═" * 56)
        print(f"  {'Asset':<10} {'Chain':<12} {'Balance':>12} {'Value (USD)':>14}")
        print("  " + "─" * 50)
        for h in sorted(p.holdings, key=lambda x: x.value_usd, reverse=True):
            print(f"  {h.symbol:<10} {h.chain:<12} {h.balance:>12,.4f} ${h.value_usd:>13,.2f}")
        print("  " + "─" * 50)
        print(f"  {'Total':<36} ${p.total_value:>13,.2f}")
        print(f"  {'24h Change':<36} {p.total_change_24h:>+12.2f}%")
        print("═" * 56 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Crypto Portfolio Tracker")
    parser.add_argument("--show", action="store_true", help="Show current portfolio")
    parser.add_argument("--chain", help="Filter by chain")
    parser.add_argument("--export", choices=["csv", "json"], help="Export format")
    parser.add_argument("--output", default="portfolio_export", help="Output file path")
    parser.add_argument("--pnl", action="store_true", help="Show P&L analysis")
    parser.add_argument("--period", default="30d", help="Period for P&L (7d, 30d, 90d, 1y)")
    parser.add_argument("--alert", help="Set alert for token")
    parser.add_argument("--above", type=float, help="Alert when price above")
    parser.add_argument("--below", type=float, help="Alert when price below")
    parser.add_argument("--config", default="config.json", help="Config file path")
    args = parser.parse_args()

    tracker = PortfolioTracker(args.config)
    holdings = tracker.load_holdings()

    if args.chain:
        holdings = [h for h in holdings if h.chain == args.chain]

    print("Fetching latest prices...")
    holdings = tracker.update_prices(holdings)
    tracker.build_portfolio(holdings)

    if args.export == "csv":
        tracker.export_csv(f"{args.output}.csv")
    elif args.export == "json":
        data = {"portfolio": asdict(tracker.portfolio)}
        with open(f"{args.output}.json", "w") as f:
            json.dump(data, f, indent=2)
        print(f"Portfolio exported to {args.output}.json")
    else:
        tracker.print_portfolio()

    if args.pnl:
        allocation = tracker.get_allocation()
        print("\nPortfolio Allocation:")
        for symbol, pct in allocation.items():
            bar = "█" * int(pct / 2)
            print(f"  {symbol:<8} {pct:>6.2f}% {bar}")


if __name__ == "__main__":
    main()
