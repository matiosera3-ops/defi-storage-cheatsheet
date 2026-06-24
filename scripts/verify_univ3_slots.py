"""
Vérification des storage slots Uniswap v3 Pool sur Polygon.

Contrairement à Aave, le Pool Uniswap v3 n'est PAS un proxy : c'est un
contrat déployé directement par la Factory (via CREATE2), donc le storage
brut à l'adresse du pool correspond directement à son layout source,
sans décalage d'héritage à chercher au préalable.

On compare slot0() (fonction view officielle) au storage brut du slot 0,
et liquidity() (autre fonction view) au slot 1, pour confirmer.

Usage:
    python verify_univ3_slots.py

Prérequis :
    pip install web3 --break-system-packages (si pas déjà fait)
    POLYGON_RPC_URL déjà défini dans cette session (comme avant)
"""

import os
import json
from web3 import Web3

RPC_URL = os.environ.get("POLYGON_RPC_URL")
if not RPC_URL:
    raise SystemExit("POLYGON_RPC_URL n'est pas défini dans l'environnement.")

w3 = Web3(Web3.HTTPProvider(RPC_URL))
assert w3.is_connected(), "Connexion RPC Polygon échouée."

# Pool USDC/WETH 0.05% sur Polygon (Uniswap v3).
# VÉRIFIE cette adresse sur https://app.uniswap.org ou Polygonscan avant de lancer,
# pour être sûr qu'on cible le bon pool.
USDC_WETH_POOL_POLYGON = Web3.to_checksum_address("0x45dDa9cb7c25131DF268515131f647d726f50608")

POOL_ABI = json.loads("""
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
  },
  {
    "inputs": [],
    "name": "liquidity",
    "outputs": [{"internalType": "uint128", "name": "", "type": "uint128"}],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "feeGrowthGlobal0X128",
    "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "feeGrowthGlobal1X128",
    "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "token0",
    "outputs": [{"internalType": "address", "name": "", "type": "address"}],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "token1",
    "outputs": [{"internalType": "address", "name": "", "type": "address"}],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "fee",
    "outputs": [{"internalType": "uint24", "name": "", "type": "uint24"}],
    "stateMutability": "view",
    "type": "function"
  }
]
""")

pool = w3.eth.contract(address=USDC_WETH_POOL_POLYGON, abi=POOL_ABI)

print("=" * 70)
print("1. Valeurs officielles via fonctions view")
print("=" * 70)

slot0_data = pool.functions.slot0().call()
sqrtPriceX96, tick, observationIndex, observationCardinality, observationCardinalityNext, feeProtocol, unlocked = slot0_data
print(f"  sqrtPriceX96: {sqrtPriceX96}")
print(f"  tick: {tick}")
print(f"  observationIndex: {observationIndex}")
print(f"  observationCardinality: {observationCardinality}")
print(f"  observationCardinalityNext: {observationCardinalityNext}")
print(f"  feeProtocol: {feeProtocol}")
print(f"  unlocked: {unlocked}")

liquidity = pool.functions.liquidity().call()
feeGrowthGlobal0 = pool.functions.feeGrowthGlobal0X128().call()
feeGrowthGlobal1 = pool.functions.feeGrowthGlobal1X128().call()
token0 = pool.functions.token0().call()
token1 = pool.functions.token1().call()
fee = pool.functions.fee().call()

print(f"  liquidity: {liquidity}")
print(f"  feeGrowthGlobal0X128: {feeGrowthGlobal0}")
print(f"  feeGrowthGlobal1X128: {feeGrowthGlobal1}")
print(f"  token0: {token0}")
print(f"  token1: {token1}")
print(f"  fee: {fee}")

print()
print("=" * 70)
print("2. Lecture storage brute via eth_getStorageAt() - slots 0 à 7")
print("=" * 70)
print("(token0/token1/fee/tickSpacing sont immutable -> pas en storage,")
print(" ils sont dans le bytecode lui-même, donc on ne les attend pas ici)")
print()

known_values = {
    "sqrtPriceX96": (sqrtPriceX96, 160),
    "tick": (tick if tick >= 0 else tick + (1 << 24), 24),
    "observationIndex": (observationIndex, 16),
    "observationCardinality": (observationCardinality, 16),
    "observationCardinalityNext": (observationCardinalityNext, 16),
    "feeProtocol": (feeProtocol, 8),
    "unlocked": (int(unlocked), 8),
    "liquidity": (liquidity, 128),
    "feeGrowthGlobal0X128": (feeGrowthGlobal0, 256),
    "feeGrowthGlobal1X128": (feeGrowthGlobal1, 256),
}

for slot_num in range(8):
    raw = w3.eth.get_storage_at(USDC_WETH_POOL_POLYGON, slot_num)
    raw_int = int.from_bytes(raw, "big")
    print(f"--- slot {slot_num} ---")
    print(f"  raw: 0x{raw.hex()}")

    matches = []
    for name, (value, bits) in known_values.items():
        if value == 0:
            continue
        mask = (1 << bits) - 1
        for shift in range(0, 256 - bits + 1, 4):
            extracted = (raw_int >> shift) & mask
            if extracted == value:
                matches.append((name, shift, bits))
    if matches:
        for name, shift, bits in matches:
            print(f"  -> MATCH: {name} (bits {shift}-{shift+bits-1})")
    else:
        print("  -> aucun match (champ probablement à 0, ou pas dans la liste testée)")
    print()

print("COPIE-COLLE toute cette sortie et renvoie-la.")
