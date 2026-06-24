"""
Diagnostic avancé : pourquoi les slots calculés renvoient zéro.

Hypothèses testées :
1. Le contrat à AAVE_V3_POOL_POLYGON est un proxy -> lire le slot EIP-1967
   pour trouver l'adresse de l'implémentation réelle.
2. Vérifier qu'il y a bien du bytecode à cette adresse (sanity check).
3. Tester plusieurs index de slot de départ pour _reserves, au cas où
   l'héritage Solidity décale le layout par rapport à notre hypothèse.

Usage :
    python diagnose_proxy.py
"""

import os
from web3 import Web3

RPC_URL = os.environ.get("POLYGON_RPC_URL")
if not RPC_URL:
    raise SystemExit("POLYGON_RPC_URL n'est pas défini dans l'environnement.")

w3 = Web3(Web3.HTTPProvider(RPC_URL))
assert w3.is_connected(), "Connexion RPC Polygon échouée."

AAVE_V3_POOL_POLYGON = Web3.to_checksum_address("0x794a61358D6845594F94dc1DB02A252b5b4814aD")
USDC_POLYGON = Web3.to_checksum_address("0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359")
KNOWN_ATOKEN = Web3.to_checksum_address("0xA4D94019934D8333Ef880ABFFbF2FDd611C762BD")

print("=" * 70)
print("0. Sanity check : code déployé aux adresses clés")
print("=" * 70)
for label, addr in [
    ("Pool (proxy présumé)", AAVE_V3_POOL_POLYGON),
    ("aToken USDC (connu via getReserveData)", KNOWN_ATOKEN),
]:
    code = w3.eth.get_code(addr)
    print(f"  {label} ({addr}): {len(code)} bytes de bytecode")

print()
print("=" * 70)
print("1. Slot EIP-1967 (implementation address standard pour proxys)")
print("=" * 70)
# Slot standard EIP-1967 : bytes32(uint256(keccak256('eip1967.proxy.implementation')) - 1)
EIP1967_IMPL_SLOT = int(Web3.keccak(text="eip1967.proxy.implementation").hex(), 16) - 1
raw = w3.eth.get_storage_at(AAVE_V3_POOL_POLYGON, EIP1967_IMPL_SLOT)
impl_addr = "0x" + raw.hex()[-40:]
print(f"  Slot EIP-1967: {hex(EIP1967_IMPL_SLOT)}")
print(f"  Valeur brute : 0x{raw.hex()}")
print(f"  -> Adresse implémentation (si proxy EIP-1967): {impl_addr}")
if int(impl_addr, 16) != 0:
    impl_code = w3.eth.get_code(Web3.to_checksum_address(impl_addr))
    print(f"  Bytecode à cette adresse : {len(impl_code)} bytes")
else:
    print("  -> Vide : ce n'est probablement PAS un proxy EIP-1967 standard.")
    print("  -> Aave utilise souvent un proxy custom (InitializableAdminUpgradeabilityProxy).")
    print("  -> Slot d'implémentation Aave custom (legacy OpenZeppelin):")
    AAVE_CUSTOM_IMPL_SLOT = int(
        "0x7050c9e0f4ca769c69bd3a8ef740bc37934f8e2c036e5a723fd8ee048ed3f01", 16
    )
    raw2 = w3.eth.get_storage_at(AAVE_V3_POOL_POLYGON, AAVE_CUSTOM_IMPL_SLOT)
    impl_addr2 = "0x" + raw2.hex()[-40:]
    print(f"     Slot: {hex(AAVE_CUSTOM_IMPL_SLOT)}")
    print(f"     Valeur brute: 0x{raw2.hex()}")
    print(f"     -> Adresse implémentation candidate: {impl_addr2}")
    if int(impl_addr2, 16) != 0:
        impl_code2 = w3.eth.get_code(Web3.to_checksum_address(impl_addr2))
        print(f"     Bytecode à cette adresse: {len(impl_code2)} bytes")

print()
print("=" * 70)
print("2. Test de plusieurs index de slot de départ pour _reserves")
print("=" * 70)


def mapping_slot(key_address: str, mapping_slot_index: int) -> int:
    key_padded = bytes.fromhex(key_address[2:].rjust(64, "0"))
    slot_padded = mapping_slot_index.to_bytes(32, "big")
    return int.from_bytes(Web3.keccak(key_padded + slot_padded), "big")


# On sait (via getReserveData) que liquidityIndex pour USDC = 1146951581832615503135818356
# On cherche quel index de slot de départ (0 à 60) donne un slot+1 qui contient cette valeur
# packée avec currentLiquidityRate dans les 256 bits.
TARGET_LIQUIDITY_INDEX = 1146951581832615503135818356

found = False
for start_index in range(0, 60):
    base = mapping_slot(USDC_POLYGON, start_index)
    raw_slot1 = w3.eth.get_storage_at(AAVE_V3_POOL_POLYGON, base + 1)
    raw_int = int.from_bytes(raw_slot1, "big")
    # liquidityIndex est censé être dans les 128 bits de poids faible de ce slot
    lower_128 = raw_int & ((1 << 128) - 1)
    if lower_128 == TARGET_LIQUIDITY_INDEX:
        print(f"  MATCH trouvé ! mapping slot index = {start_index}")
        print(f"  base slot = {hex(base)}")
        found = True
        break

if not found:
    print("  Aucun match trouvé entre les index 0 et 59.")
    print("  -> Le layout est probablement différent de notre hypothèse de base,")
    print("     ou _reserves n'est pas un mapping direct à un slot simple.")
    print("  -> On devra inspecter le bytecode/source de l'implémentation directement.")

print()
print("COPIE-COLLE toute cette sortie et renvoie-la.")
