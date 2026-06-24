---
id: intro
title: Introduction
sidebar_position: 1
slug: /
---

# DeFi Storage Cheatsheet

Verified EVM storage slot layouts for two of the most-used DeFi protocols — **Aave v3** and **Uniswap v3** — so you can read on-chain state directly via `eth_getStorageAt`, without paying gas and without needing the full contract ABI.

## Why direct storage reads?

Calling a `view` function like `getReserveData()` or `slot0()` works fine for occasional reads, but if you're building something that polls state frequently — a monitoring bot, a liquidation watcher, a fast indexer — `eth_getStorageAt` has real advantages:

- **No ABI required** — just the slot number and a bit mask.
- **Slightly cheaper / faster on some RPC providers**, since it skips contract execution (no EVM call, just a state read).
- **Works even if the contract's `view` function reverts** under unusual conditions (rare, but it happens with paused or upgraded contracts).

The tradeoff: storage layouts are an implementation detail, not a stable public interface. They can change between protocol versions, and proxy contracts add a layer of indirection that isn't obvious from reading the public-facing contract alone. That's exactly why every slot in this repo was checked empirically rather than assumed from source code.

## What "verified" means here

For every slot documented in this cheatsheet:

1. We called the protocol's own `view` function (e.g. `getReserveData()`, `slot0()`) to get the ground-truth value.
2. We read the raw storage slot via `eth_getStorageAt` on the same contract, same block range.
3. We confirmed the raw bytes contain the same value, at a specific bit offset.

If a value couldn't be verified this way (for example, a field that's structurally present but always zero on every live deployment — see the [Aave v3](./aave-v3.md) page for `currentStableBorrowRate`), it's marked clearly rather than presented as confirmed.

See [Methodology](./methodology.md) for the full verification process and the scripts used.

## Quick links

- [Aave v3 — `ReserveData` layout](./aave-v3.md)
- [Uniswap v3 — `slot0` and pool storage](./uniswap-v3.md)

## Built alongside [defi-mcp](https://github.com/matiosera3-ops/defi-mcp)

This cheatsheet grew out of building [`defi-mcp`](https://github.com/matiosera3-ops/defi-mcp), an MCP server giving AI agents direct on-chain DeFi data access (Aave v3 positions, Chainlink prices, Uniswap v3 swap simulation, across Polygon and Arbitrum). If you're working with `web3.py` on these protocols, that project's source is a good reference alongside this cheatsheet.
