# Crypto Portfolio Tracker

A multi-chain cryptocurrency portfolio tracker that monitors holdings across Ethereum, Bitcoin, Solana, Polygon, and other EVM-compatible chains. Real-time price tracking, P&L calculation, and portfolio analytics.

## Features

- **Multi-Chain Support** - Ethereum, Bitcoin, Solana, Polygon, BSC, Arbitrum, Avalanche
- **Real-Time Prices** - Fetches live prices from CoinGecko API
- **Token Discovery** - Automatically detects ERC-20 tokens for any wallet
- **P&L Tracking** - Cost basis tracking with FIFO/LIFO methods
- **Portfolio Analytics** - Asset allocation, historical performance, drawdown analysis
- **Alerts** - Price and portfolio value notifications
- **Export** - CSV and JSON export for tax reporting

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Create a `config.json`:
```json
{
  "wallets": {
    "ethereum": ["0xYourEthAddress"],
    "bitcoin": ["bc1qYourBtcAddress"],
    "solana": ["YourSolanaAddress"]
  },
  "currency": "USD",
  "coingecko_api_key": "optional_api_key"
}
```

## Usage

```bash
# View current portfolio
python tracker.py --show

# Check specific chain
python tracker.py --chain ethereum

# Export to CSV
python tracker.py --export csv --output portfolio.csv

# Set up price alerts
python tracker.py --alert ETH --above 3000 --below 2000

# Historical P&L
python tracker.py --pnl --period 30d
```

## Example Output

```
══════════════════════════════════════════════════
  Crypto Portfolio Summary
  Updated: 2024-01-15 14:30 UTC
══════════════════════════════════════════════════
  Asset     Chain      Balance      Value (USD)
  ──────────────────────────────────────────────
  ETH       Ethereum   12.500       $31,250.00
  USDC      Ethereum   5,000.00     $5,000.00
  UNI       Ethereum   250.00       $1,750.00
  BTC       Bitcoin    0.750        $33,750.00
  SOL       Solana     100.00       $10,000.00
  ──────────────────────────────────────────────
  Total                           $81,750.00
  24h Change                      +2.34%
══════════════════════════════════════════════════
```

## License

MIT License
