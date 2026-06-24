# Verification scripts

These are the exact scripts used to build the layouts documented in this cheatsheet. Run them yourself to re-verify against a different chain, asset, or after a protocol upgrade.

## Setup

```bash
pip install web3
export POLYGON_RPC_URL="your-rpc-url-here"   # Linux/macOS
# or, on Windows PowerShell:
# $env:POLYGON_RPC_URL = "your-rpc-url-here"
```

## Scripts

- **`verify_aave_slots.py`** — first attempt, assumes `_reserves` is at mapping slot index 0. **This is wrong** (kept here to show the dead end) — it returns all zeros because the Pool address is a proxy and the real layout doesn't start at slot 0.
- **`diagnose_proxy.py`** — finds the real implementation address behind the EIP-1967 proxy, and brute-forces mapping slot indices to find the correct one (confirmed: index 52 for the Polygon deployment as of this repo's last verification).
- **`map_all_slots.py`** — once the correct base slot is known, this maps every field in `ReserveData` to its exact bit offset by cross-matching against `getReserveData()`.
- **`verify_univ3_slots.py`** — same cross-matching approach for Uniswap v3 `slot0` and related slots. No proxy involved, so this one is much more direct.

## A note on the brute-force approach

Brute-forcing mapping slot indices (`diagnose_proxy.py`) works because we have a known, non-zero value (`liquidityIndex`) to match against. If you're investigating a contract where you don't have any known value to confirm against, this approach won't work — you'd need to read the implementation's actual inherited contract chain to count storage slots manually, which is considerably more tedious and error-prone.
