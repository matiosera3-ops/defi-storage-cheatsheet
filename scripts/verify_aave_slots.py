"""
Vérification des storage slots Aave v3 Pool sur Polygon.

Objectif : lire le storage brut via eth_getStorageAt() et le comparer
à ce que retourne la fonction officielle getReserveData() (appel view).
Si les deux concordent, le slot calculé est confirmé correct.

Usage :
    python verify_aave_slots.py

Prérequis :
    pip install web3 --break-system-packages   (si pas déjà installé)
    Variable d'environnement POLYGON_RPC_URL déjà configurée chez toi.
"""

import os
import json
from web3 import Web3

# --- Configuration ---
RPC_URL = os.environ.get("POLYGON_RPC_URL")
if not RPC_URL:
    raise SystemExit("POLYGON_RPC_URL n'est pas défini dans l'environnement.")

w3 = Web3(Web3.HTTPProvider(RPC_URL))
assert w3.is_connected(), "Connexion RPC Polygon échouée."

# Adresse du Aave v3 Pool sur Polygon (vérifie sur https://aave.com/docs/resources/addresses
# que c'est bien l'adresse à jour avant de continuer)
AAVE_V3_POOL_POLYGON = Web3.to_checksum_address("0x794a61358D6845594F94dc1DB02A252b5b4814aD")

# USDC natif sur Polygon (vérifie aussi cette adresse avant usage)
USDC_POLYGON = Web3.to_checksum_address("0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359")

# ABI minimal pour getReserveData (struct ReserveData, version aave-v3-core "classique")
POOL_ABI = json.loads("""
[
  {
    "inputs": [{"internalType": "address", "name": "asset", "type": "address"}],
    "name": "getReserveData",
    "outputs": [
      {
        "components": [
          {"components": [{"internalType": "uint256","name": "data","type": "uint256"}],
           "internalType": "struct DataTypes.ReserveConfigurationMap","name": "configuration","type": "tuple"},
          {"internalType": "uint128", "name": "liquidityIndex", "type": "uint128"},
          {"internalType": "uint128", "name": "currentLiquidityRate", "type": "uint128"},
          {"internalType": "uint128", "name": "variableBorrowIndex", "type": "uint128"},
          {"internalType": "uint128", "name": "currentVariableBorrowRate", "type": "uint128"},
          {"internalType": "uint128", "name": "currentStableBorrowRate", "type": "uint128"},
          {"internalType": "uint40", "name": "lastUpdateTimestamp", "type": "uint40"},
          {"internalType": "uint16", "name": "id", "type": "uint16"},
          {"internalType": "address", "name": "aTokenAddress", "type": "address"},
          {"internalType": "address", "name": "stableDebtTokenAddress", "type": "address"},
          {"internalType": "address", "name": "variableDebtTokenAddress", "type": "address"},
          {"internalType": "address", "name": "interestRateStrategyAddress", "type": "address"},
          {"internalType": "uint128", "name": "accruedToTreasury", "type": "uint128"},
          {"internalType": "uint128", "name": "unbacked", "type": "uint128"},
          {"internalType": "uint128", "name": "isolationModeTotalDebt", "type": "uint128"}
        ],
        "internalType": "struct DataTypes.ReserveData",
        "name": "",
        "type": "tuple"
      }
    ],
    "stateMutability": "view",
    "type": "function"
  }
]
""")

pool = w3.eth.contract(address=AAVE_V3_POOL_POLYGON, abi=POOL_ABI)

print("=" * 70)
print("1. Valeurs officielles via getReserveData() (fonction view)")
print("=" * 70)
reserve_data = pool.functions.getReserveData(USDC_POLYGON).call()
fields = [
    "configuration", "liquidityIndex", "currentLiquidityRate",
    "variableBorrowIndex", "currentVariableBorrowRate", "currentStableBorrowRate",
    "lastUpdateTimestamp", "id", "aTokenAddress", "stableDebtTokenAddress",
    "variableDebtTokenAddress", "interestRateStrategyAddress",
    "accruedToTreasury", "unbacked", "isolationModeTotalDebt",
]
for name, value in zip(fields, reserve_data):
    print(f"  {name}: {value}")

print()
print("=" * 70)
print("2. Lecture storage brute via eth_getStorageAt()")
print("=" * 70)

# _reserves est mapping(address => ReserveData) au slot 0 de PoolStorage.
# Le slot de base pour reserve[USDC] = keccak256(abi.encode(USDC_address, uint256(0)))
BASE_MAPPING_SLOT = 0

def mapping_slot(key_address: str, mapping_slot_index: int) -> int:
    """Calcule le slot de base pour mapping(address => X) à un index de slot donné."""
    key_padded = bytes.fromhex(key_address[2:].rjust(64, "0"))
    slot_padded = mapping_slot_index.to_bytes(32, "big")
    return int.from_bytes(Web3.keccak(key_padded + slot_padded), "big")

base_slot = mapping_slot(USDC_POLYGON, BASE_MAPPING_SLOT)
print(f"  Slot de base calculé pour _reserves[USDC]: {hex(base_slot)}")

# Le struct ReserveData packe plusieurs champs par slot de 32 bytes (256 bits).
# D'après DataTypes.sol (aave-v3-core, version classique) :
#   slot+0 : configuration (uint256 complet, 256 bits)
#   slot+1 : liquidityIndex (128) + currentLiquidityRate (128)
#   slot+2 : variableBorrowIndex (128) + currentVariableBorrowRate (128)
#   slot+3 : currentStableBorrowRate (128) + lastUpdateTimestamp (40) + id (16) + reste padding
#   slot+4 : aTokenAddress (160 bits utilisés sur 256)
#   slot+5 : stableDebtTokenAddress
#   slot+6 : variableDebtTokenAddress
#   slot+7 : interestRateStrategyAddress
#   slot+8 : accruedToTreasury (128) + unbacked (128)
#   slot+9 : isolationModeTotalDebt
#
# ATTENTION : ce découpage est une hypothèse basée sur la lecture du code source.
# Le script lit chaque slot et on COMPARE au résultat de getReserveData() ci-dessus
# pour confirmer ou corriger cette hypothèse avant de la publier dans la cheatsheet.

for offset in range(10):
    slot = base_slot + offset
    raw = w3.eth.get_storage_at(AAVE_V3_POOL_POLYGON, slot)
    print(f"  slot+{offset} ({hex(slot)}): 0x{raw.hex()}")

print()
print("=" * 70)
print("COPIE-COLLE toute la sortie ci-dessus et renvoie-la pour qu'on")
print("construise la cheatsheet avec des slots vérifiés et confirmés.")
print("=" * 70)
