# defi-storage-cheatsheet

> Verified EVM storage slot layouts for Aave v3 and Uniswap v3 — read protocol state directly via `eth_getStorageAt`, no gas, no full ABI required. Includes ready-to-use `web3.py` snippets.

📖 **Live docs:** _link added after first GitHub Pages deploy_

## Why this exists

Most EVM storage documentation is either purely theoretical (how the EVM stores data in general) or written for `ethers.js`. There's very little that gives you, concretely, "here is the slot for `liquidityIndex` on the Aave v3 Pool, here's how to read it in 3 lines of `web3.py`."

This repo closes that gap for two of the most-used DeFi protocols. Every slot documented here was **verified empirically** — read live via `eth_getStorageAt` on Polygon mainnet and cross-checked against the protocol's own `view` functions (`getReserveData()`, `slot0()`) — not just inferred from reading Solidity source.

## What's inside

- **Aave v3** — `ReserveData` struct layout (Polygon Pool, proxy-aware: the real implementation lives behind an EIP-1967 proxy, and the actual mapping slot index was reverse-engineered, not assumed)
- **Uniswap v3** — `slot0` packed layout, `feeGrowthGlobal0X128`/`feeGrowthGlobal1X128`, `liquidity`
- Ready-to-run `web3.py` snippets for each
- Notes on what's safe to assume across chains (Polygon/Arbitrum) vs. what must be re-verified per deployment

## Quick start (read this before trusting any slot)

Storage layouts can shift between contract versions and between proxy implementations. Every value in this repo was checked against a **specific contract address on Polygon**, on a **specific date**. Re-verify against your target chain/contract before using this in production — the `scripts/` folder has the exact verification scripts used to build this cheatsheet, so you can re-run them yourself.

## Local development (Docusaurus)

```bash
npm install
npm run start
```

This starts a local dev server at `http://localhost:3000`.

```bash
npm run build
```

Builds the static site into `build/`, ready to deploy to GitHub Pages.

## Deploying to GitHub Pages

```bash
npm run deploy
```

(Requires `GIT_USER` env var or SSH access configured — see `docusaurus.config.js` for the `organizationName`/`projectName` you'll need to adjust to your own GitHub username.)

## Related projects

- [defi-mcp](https://github.com/matiosera3-ops/defi-mcp) — MCP server giving AI agents direct on-chain DeFi data access (Aave v3 positions, Chainlink prices, Uniswap v3 swap simulation). The storage knowledge in this cheatsheet comes directly from building that project.

## Contributing

Found a slot that doesn't match on your chain/deployment? Open an issue with the contract address, chain, and the raw `eth_getStorageAt` output — PRs with verification scripts included are especially welcome.

## License

MIT
