"""
Mapping complet et vérifié des slots ReserveData (Aave v3, Pool Polygon).

On a confirmé : _reserves est au mapping slot index 52 dans le contrat
d'implémentation réel (proxy EIP-1967 à 0x6030db98...).

Ce script lit tous les slots de base+0 à base+9 pour USDC, et compare
automatiquement chaque valeur (et sous-valeur packée) à ce que retourne
getReserveData(), pour confirmer précisément quel champ vit à quel offset
et à quelle position de bits.

Usage:
    python map_all_slots.py
"""

import os
import json
from web3 import Web3

RPC_URL = os.environ.get("POLYGON_RPC_URL")
if not RPC_URL:
    raise SystemExit("POLYGON_RPC_URL n'est pas défini dans l'environnement.")

w3 = Web3(Web3.HTTPProvider(RPC_URL))
assert w3.is_connected(), "Connexion RPC Polygon échouée."

AAVE_V3_POOL_POLYGON = Web3.to_checksum_address("0x794a61358D6845594F94dc1DB02A252b5b4814aD")
USDC_POLYGON = Web3.to_checksum_address("0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359")
MAPPING_SLOT_INDEX = 52  # confirmé empiriquement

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
reserve_data = pool.functions.getReserveData(USDC_POLYGON).call()

(
    configuration, liquidityIndex, currentLiquidityRate, variableBorrowIndex,
    currentVariableBorrowRate, currentStableBorrowRate, lastUpdateTimestamp,
    id_, aTokenAddress, stableDebtTokenAddress, variableDebtTokenAddress,
    interestRateStrategyAddress, accruedToTreasury, unbacked, isolationModeTotalDebt,
) = reserve_data

# Valeurs connues à chercher dans le storage brut, avec leur nom et taille en bits.
known_values = {
    "configuration.data": (configuration[0], 256),
    "liquidityIndex": (liquidityIndex, 128),
    "currentLiquidityRate": (currentLiquidityRate, 128),
    "variableBorrowIndex": (variableBorrowIndex, 128),
    "currentVariableBorrowRate": (currentVariableBorrowRate, 128),
    "currentStableBorrowRate": (currentStableBorrowRate, 128),
    "lastUpdateTimestamp": (lastUpdateTimestamp, 40),
    "id": (id_, 16),
    "aTokenAddress": (int(aTokenAddress, 16), 160),
    "stableDebtTokenAddress": (int(stableDebtTokenAddress, 16), 160),
    "variableDebtTokenAddress": (int(variableDebtTokenAddress, 16), 160),
    "interestRateStrategyAddress": (int(interestRateStrategyAddress, 16), 160),
    "accruedToTreasury": (accruedToTreasury, 128),
    "unbacked": (unbacked, 128),
    "isolationModeTotalDebt": (isolationModeTotalDebt, 128),
}


def key_address_padded(addr):
    return bytes.fromhex(addr[2:].rjust(64, "0"))


base_slot = int.from_bytes(
    Web3.keccak(key_address_padded(USDC_POLYGON) + MAPPING_SLOT_INDEX.to_bytes(32, "big")),
    "big",
)

print("=" * 70)
print(f"Slot de base confirmé (mapping index {MAPPING_SLOT_INDEX}): {hex(base_slot)}")
print("=" * 70)
print()

for offset in range(10):
    slot = base_slot + offset
    raw = w3.eth.get_storage_at(AAVE_V3_POOL_POLYGON, slot)
    raw_int = int.from_bytes(raw, "big")
    print(f"--- slot+{offset} ({hex(slot)}) ---")
    print(f"  raw: 0x{raw.hex()}")

    # Cherche quelles valeurs connues correspondent à une sous-partie de ce slot
    matches = []
    for name, (value, bits) in known_values.items():
        mask = (1 << bits) - 1
        # teste tous les décalages possibles (par pas de 8 bits, alignement standard Solidity)
        for shift in range(0, 256 - bits + 1, 8):
            extracted = (raw_int >> shift) & mask
            if extracted == value and value != 0:
                matches.append((name, shift, bits))

    if matches:
        for name, shift, bits in matches:
            print(f"  -> MATCH: {name} (bits {shift}-{shift+bits-1})")
    else:
        print("  -> aucune valeur connue trouvée dans ce slot (probablement 0/non-initialisé pour ce champ, ou champ non listé ci-dessus)")
    print()

print("COPIE-COLLE toute cette sortie et renvoie-la — ça nous donnera")
print("le mapping complet et vérifié pour la cheatsheet.")
