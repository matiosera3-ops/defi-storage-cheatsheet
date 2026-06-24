---
id: methodology
title: Methodology
sidebar_position: 2
---

# Methodology

This page documents exactly how each slot in this cheatsheet was verified, including the dead ends and the cases where empirical verification wasn't fully possible.

## The verification loop

For each protocol, the same three-step process was used:

1. **Call the official `view` function** for a known, real asset/pool (e.g. `getReserveData(USDC)` on Aave, `slot0()` on a live Uniswap pool) to get ground-truth values.
2. **Read raw storage** at candidate slots via `eth_getStorageAt`.
3. **Cross-match**: for each known value, scan the raw bytes at different bit offsets to find where it lives. A match at a specific offset, repeated and consistent across multiple fields in the same slot, confirms the layout.

This is more reliable than reading Solidity source alone, for one important reason: **source code tells you the struct definition, but not necessarily where that struct lives in the deployed contract's storage** — especially behind a proxy, or when a contract inherits from several parent contracts that each consume storage slots before the struct you care about.

## Aave v3: the proxy problem

The first attempt assumed `_reserves` (the mapping holding all `ReserveData`) lived at storage slot `0` of the Aave v3 Pool contract on Polygon, based on reading [`PoolStorage.sol`](https://github.com/aave/aave-v3-core/blob/master/contracts/protocol/pool/PoolStorage.sol) in isolation.

That assumption was wrong. Reading the candidate slot returned all zeroes, despite `getReserveData()` returning real, non-zero data.

The reason: **the Pool contract at the well-known address is a proxy**, not the implementation itself. Reading the [EIP-1967](https://eips.ethereum.org/EIPS/eip-1967) implementation slot confirmed this — the real logic (and the real storage layout starting point) lives at a separate implementation address. `PoolStorage` doesn't start at slot 0 of that implementation either, because Aave's contracts inherit from several parent contracts (`VersionedInitializable` and others) that consume storage slots first.

The fix: rather than guessing the correct offset, we brute-forced mapping slot indices (0 through ~60) and checked which one produced a `liquidityIndex` value matching `getReserveData()`. Index **52** was the match.

```python
# Simplified version of the approach used
for start_index in range(0, 60):
    base = mapping_slot(asset_address, start_index)
    raw = eth_getStorageAt(pool_address, base + 1)
    if extract_lower_128_bits(raw) == known_liquidity_index:
        print(f"Found it: mapping slot index = {start_index}")
        break
```

This number (52) is specific to this deployment of the Aave v3 Pool implementation. **If Aave upgrades the implementation contract, this could shift.** Always re-verify against the current implementation address before relying on this in production.

## Aave v3: the field that can't be verified live

`ReserveDataLegacy` (the struct definition used by the classic `aave-v3-core` deployment) includes a `currentStableBorrowRate` field. Structurally, it's there — but Aave deprecated stable-rate borrowing in v3 because [it proved economically unsustainable](https://aave.com/docs/resources/changelog), which means this field is `0` on every live reserve, on every market, with no exceptions.

That's a case where empirical verification is structurally impossible: there's no live data anywhere on-chain to confirm against. The bit range for this field is documented based on the struct definition in source, with this caveat noted explicitly — not presented as independently confirmed the way the other fields are.

## Uniswap v3: simpler, no proxy

Unlike Aave, a Uniswap v3 Pool contract is deployed directly by the Factory via `CREATE2` — there's no proxy indirection to account for. This made verification considerably more direct: slot 0 corresponds exactly to the `slot0` struct as declared in [`UniswapV3Pool.sol`](https://github.com/Uniswap/v3-core/blob/main/contracts/UniswapV3Pool.sol), with no offset-hunting required.

One subtlety worth flagging for anyone repeating this process: naive bit-shift matching can produce false positives when two fields happen to share a common value (for example, `observationCardinality` and `observationCardinalityNext` were both `65535` on the pool tested, so an automated scan matched both at multiple shift positions — only one of those matches reflects the real field boundary, determined by checking against the struct's declared field order and total bit width).

## Reproducing this yourself

The exact scripts used for this verification are in [`/scripts`](https://github.com/matiosera3-ops/defi-storage-cheatsheet/tree/main/scripts) in this repo. They require:

- `pip install web3`
- An RPC URL for the chain you're checking (the originals were run against Polygon mainnet via Alchemy)

Re-running them against a different chain, a different asset, or after a protocol upgrade is the right way to confirm these layouts still hold before depending on them.
