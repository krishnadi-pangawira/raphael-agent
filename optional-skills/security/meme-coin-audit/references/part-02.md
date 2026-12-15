1. **Jito bundles** (Solana) — submit with priority tip, atomic with no MEV window
2. **Flashbots Protect RPC** (Ethereum) — private mempool submission
3. **MEV-protected DEX aggregators** — Jupiter's slippage protection, 1inch Fusion, CoWSwap
4. **Splitting orders** — N smaller trades vs 1 large; reduces sandwich profitability per trade

If the mint is so illiquid that even split orders sandwich — that's the signal to skip the trade, not the signal to use better tooling.