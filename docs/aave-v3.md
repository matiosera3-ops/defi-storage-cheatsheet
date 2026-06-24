---
id: aave-v3
title: Aave v3 — ReserveData layout
sidebar_position: 1
---

# Aave v3 — `ReserveData` storage layout

:::caution Proxy contract — read this first
The Aave v3 Pool address you interact with (e.g. `0x794a61358D6845594F94dc1DB02A252b5b4814aD` on Polygon) is an **EIP-1967 proxy**. The storage layout below applies to the **implementation contract** behind that proxy, and the mapping slot index (`52`) was determined empirically for this specific deployment — see [Methodology](./methodology.md) for how, and re-verify if Aave upgrades the implementation.
:::

## Finding the base slot

`_reserves` is `mapping(address => ReserveData)`. To find the storage slot for a specific asset's reserve data:

```python
from web3 import Web3

def reserve_base_slot(asset_address: str, mapping_slot_index: int = 52) -> int:
    """
    Returns the base storage slot for _reserves[asset_address].

    mapping_slot_index=52 is verified for the Aave v3 Pool implementation
    on Polygon as of the verification date in this repo's commit history.
    Re-verify if you're targeting a different chain or after a protocol upgrade.
    """
    key_padded = bytes.fromhex(asset_address[2:].rjust(64, "0"))
    slot_padded = mapping_slot_index.to_bytes(32, "big")
    return int.from_bytes(Web3.keccak(key_padded + slot_padded), "big")
```

## Verified slot layout <span className="verified-badge">empirically confirmed</span>

Relative to the base slot above (`base+0` through `base+9`):

| Offset | Field(s) | Bit range | Type |
|---|---|---|---|
| `base+0` | `configuration.data` | 0–255 | `uint256` |
| `base+1` | `liquidityIndex` | 0–127 | `uint128` |
| `base+1` | `currentLiquidityRate` | 128–255 | `uint128` |
| `base+2` | `variableBorrowIndex` | 0–127 | `uint128` |
| `base+2` | `currentVariableBorrowRate` | 128–255 | `uint128` |
| `base+3` | `lastUpdateTimestamp` | 128–167 | `uint40` |
| `base+3` | `id` | 168–183 | `uint16` |
| `base+4` | `aTokenAddress` | 0–159 | `address` |
| `base+5` | `stableDebtTokenAddress` | 0–159 | `address` |
| `base+6` | `variableDebtTokenAddress` | 0–159 | `address` |
| `base+7` | `interestRateStrategyAddress` | 0–159 | `address` |
| `base+8` | `accruedToTreasury` | 0–127 | `uint128` |
| `base+8` | `unbacked` | 128–255 | `uint128` |
| `base+9` | `isolationModeTotalDebt` | 0–127 | `uint128` |

:::note `base+3`, bits 0–127
Per the [`ReserveDataLegacy` struct definition](https://github.com/aave-dao/aave-v3-origin/blob/main/src/contracts/protocol/libraries/types/DataTypes.sol), `currentStableBorrowRate` (`uint128`) occupies this range. <span className="unverified-badge">structurally documented, not empirically verifiable</span> — Aave deprecated stable-rate borrowing in v3, so this field is `0` on every live reserve. There's no live deployment where this value is non-zero to confirm against. See [Methodology](./methodology.md#aave-v3-the-field-that-cant-be-verified-live).
:::

## Reading it with `web3.py`

```python
from web3 import Web3

w3 = Web3(Web3.HTTPProvider("YOUR_POLYGON_RPC_URL"))

AAVE_V3_POOL = Web3.to_checksum_address("0x794a61358D6845594F94dc1DB02A252b5b4814aD")
USDC = Web3.to_checksum_address("0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359")

def reserve_base_slot(asset_address: str, mapping_slot_index: int = 52) -> int:
    key_padded = bytes.fromhex(asset_address[2:].rjust(64, "0"))
    slot_padded = mapping_slot_index.to_bytes(32, "big")
    return int.from_bytes(Web3.keccak(key_padded + slot_padded), "big")

base = reserve_base_slot(USDC)

# liquidityIndex + currentLiquidityRate, packed in base+1
raw_slot1 = w3.eth.get_storage_at(AAVE_V3_POOL, base + 1)
raw_int = int.from_bytes(raw_slot1, "big")

liquidity_index = raw_int & ((1 << 128) - 1)
current_liquidity_rate = raw_int >> 128

print(f"liquidityIndex: {liquidity_index}")
print(f"currentLiquidityRate: {current_liquidity_rate}")

# aTokenAddress, base+4
raw_slot4 = w3.eth.get_storage_at(AAVE_V3_POOL, base + 4)
a_token_address = Web3.to_checksum_address("0x" + raw_slot4.hex()[-40:])
print(f"aTokenAddress: {a_token_address}")
```

## Sanity-checking against the official function

Always worth doing once when you set this up, to confirm the deployment matches what's documented here:

```python
import json

POOL_ABI = json.loads('''
[
  {
    "inputs": [{"internalType": "address", "name": "asset", "type": "address"}],
    "name": "getReserveData",
    "outputs": [{"components": [
      {"components": [{"internalType":"uint256","name":"data","type":"uint256"}],
       "internalType":"struct DataTypes.ReserveConfigurationMap","name":"configuration","type":"tuple"},
      {"internalType":"uint128","name":"liquidityIndex","type":"uint128"},
      {"internalType":"uint128","name":"currentLiquidityRate","type":"uint128"}
    ], "internalType":"struct DataTypes.ReserveData","name":"","type":"tuple"}],
    "stateMutability": "view",
    "type": "function"
  }
]
''')

pool = w3.eth.contract(address=AAVE_V3_POOL, abi=POOL_ABI)
official = pool.functions.getReserveData(USDC).call()
print(f"Official liquidityIndex: {official[1]}")
# Should match the value extracted from raw storage above.
```

## See also

- [defi-mcp](https://github.com/matiosera3-ops/defi-mcp) — uses `getReserveData()` (the official function call, not raw storage) for its `get_aave_position` tool. This cheatsheet documents the lower-level alternative.
- [Methodology](./methodology.md) — how the proxy issue was diagnosed and the mapping slot index was found.
