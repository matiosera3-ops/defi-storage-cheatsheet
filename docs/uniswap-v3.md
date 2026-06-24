---
id: uniswap-v3
title: Uniswap v3 — Pool storage layout
sidebar_position: 2
---

# Uniswap v3 — Pool storage layout

Unlike Aave, a Uniswap v3 Pool is deployed **directly** by the Factory via `CREATE2` — there's no proxy to account for. The storage layout below applies directly to any Uniswap v3 pool contract.

## Verified slot layout <span className="verified-badge">empirically confirmed</span>

| Slot | Field(s) | Bit range | Type |
|---|---|---|---|
| `0` (`slot0`) | `sqrtPriceX96` | 0–159 | `uint160` |
| `0` (`slot0`) | `tick` | 160–183 | `int24` |
| `0` (`slot0`) | `observationIndex` | 184–199 | `uint16` |
| `0` (`slot0`) | `observationCardinality` | 200–215 | `uint16` |
| `0` (`slot0`) | `observationCardinalityNext` | 216–231 | `uint16` |
| `0` (`slot0`) | `feeProtocol` | 232–239 | `uint8` |
| `0` (`slot0`) | `unlocked` | 240–247 | `bool` |
| `1` | `feeGrowthGlobal0X128` | 0–255 | `uint256` |
| `2` | `feeGrowthGlobal1X128` | 0–255 | `uint256` |
| `4` | `liquidity` | 0–127 | `uint128` |

`token0`, `token1`, `fee`, and `tickSpacing` are declared `immutable` in the contract — they live in the contract's bytecode, not in storage, so they're not reachable via `eth_getStorageAt`. Use the `view` functions for those (or read them once and cache them — they never change for a given pool).

Slot `3` holds the `protocolFees` struct (`token0`/`token1` accumulated protocol fees). Slots `5` through `7` correspond to `ticks`, `tickBitmap`, and `positions` — these are mappings, so there's no single fixed slot to read without knowing the specific key (tick index or position key) you're after.

## Reading `slot0` with `web3.py`

```python
from web3 import Web3

w3 = Web3(Web3.HTTPProvider("YOUR_POLYGON_RPC_URL"))

POOL_ADDRESS = Web3.to_checksum_address("0x45dDa9cb7c25131DF268515131f647d726f50608")  # USDC/WETH 0.05%

raw = w3.eth.get_storage_at(POOL_ADDRESS, 0)
raw_int = int.from_bytes(raw, "big")

sqrt_price_x96 = raw_int & ((1 << 160) - 1)

tick_raw = (raw_int >> 160) & ((1 << 24) - 1)
# tick is a signed int24 — convert from two's complement if the top bit is set
tick = tick_raw - (1 << 24) if tick_raw >= (1 << 23) else tick_raw

observation_index = (raw_int >> 184) & ((1 << 16) - 1)
observation_cardinality = (raw_int >> 200) & ((1 << 16) - 1)
observation_cardinality_next = (raw_int >> 216) & ((1 << 16) - 1)
fee_protocol = (raw_int >> 232) & ((1 << 8) - 1)
unlocked = bool((raw_int >> 240) & 0xFF)

print(f"sqrtPriceX96: {sqrt_price_x96}")
print(f"tick: {tick}")
print(f"observationIndex: {observation_index}")
print(f"observationCardinality: {observation_cardinality}")
print(f"observationCardinalityNext: {observation_cardinality_next}")
print(f"feeProtocol: {fee_protocol}")
print(f"unlocked: {unlocked}")
```

## Reading `liquidity` (slot 4)

```python
raw_liquidity = w3.eth.get_storage_at(POOL_ADDRESS, 4)
liquidity = int.from_bytes(raw_liquidity, "big") & ((1 << 128) - 1)
print(f"liquidity: {liquidity}")
```

## Converting `sqrtPriceX96` to a human-readable price

A common next step once you have `sqrtPriceX96`: converting it into an actual token0/token1 price.

```python
def sqrt_price_x96_to_price(sqrt_price_x96: int, decimals0: int, decimals1: int) -> float:
    """Price of token0 in terms of token1."""
    price = (sqrt_price_x96 / (2 ** 96)) ** 2
    return price * (10 ** decimals0) / (10 ** decimals1)

# USDC (6 decimals) / WETH (18 decimals) example
price = sqrt_price_x96_to_price(sqrt_price_x96, decimals0=6, decimals1=18)
print(f"Price of token0 in token1: {price}")
```

## Sanity-checking against `slot0()`

```python
import json

POOL_ABI = json.loads('''
[
  {
    "inputs": [],
    "name": "slot0",
    "outputs": [
      {"internalType": "uint160", "name": "sqrtPriceX96", "type": "uint160"},
      {"internalType": "int24", "name": "tick", "type": "int24"},
      {"internalType": "uint16", "name": "observationIndex", "type": "uint16"},
      {"internalType": "uint16", "name": "observationCardinality", "type": "uint16"},
      {"internalType": "uint16", "name": "observationCardinalityNext", "type": "uint16"},
      {"internalType": "uint8", "name": "feeProtocol", "type": "uint8"},
      {"internalType": "bool", "name": "unlocked", "type": "bool"}
    ],
    "stateMutability": "view",
    "type": "function"
  }
]
''')

pool = w3.eth.contract(address=POOL_ADDRESS, abi=POOL_ABI)
official = pool.functions.slot0().call()
print(f"Official sqrtPriceX96: {official[0]}")
# Should match the value extracted from raw storage above.
```

## See also

- [defi-mcp](https://github.com/matiosera3-ops/defi-mcp) — uses Uniswap v3's `QuoterV2` contract (via a regular contract call, not raw storage) for its `simulate_swap` tool across all 4 fee tiers.
- [Methodology](./methodology.md#uniswap-v3-simpler-no-proxy) — notes on avoiding false-positive matches when two fields share the same value.
