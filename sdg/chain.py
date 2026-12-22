"""Compile, deploy and talk to the SupplyChain contract.

By default everything runs on an in-process Ethereum test chain (eth-tester / py-evm),
so no Ganache or node install is needed. Set RPC_URL to use a real node
(e.g. Anvil or Ganache at http://127.0.0.1:8545) with unlocked accounts.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

import ast

from web3 import Web3
from web3.exceptions import ContractCustomError, ContractLogicError, Web3RPCError

try:  # raised by the in-process test chain
    from eth_tester.exceptions import TransactionFailed
except ImportError:  # pragma: no cover - only when using a real node
    class TransactionFailed(Exception):
        pass

REVERTS = (ContractCustomError, ContractLogicError, Web3RPCError, TransactionFailed)

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "contracts" / "SupplyChain.sol"
BUILD_DIR = ROOT / "build"
SOLC_VERSION = "0.8.24"

ROLES = {"none": 0, "manufacturer": 1, "transporter": 2, "retailer": 3}
STATUSES = ["Manufactured", "InTransit", "Delivered", "Received"]
ERRORS = {  # custom error selector -> readable message
    "NotAdmin()": "Only the admin can do this",
    "WrongRole(uint8)": "Your role is not allowed to make this change",
    "UnknownProduct(uint256)": "Shipment not found",
    "AlreadyFinal(uint256)": "Shipment has already been received",
    "EmptyField()": "Name, origin and destination are required",
}
SELECTORS = {"0x" + Web3.keccak(text=sig)[:4].hex().removeprefix("0x"): msg for sig, msg in ERRORS.items()}


class ChainError(Exception):
    """A contract call was reverted. `str(err)` is a user-facing message."""


def compile_contract() -> dict:
    """Compile with solc (downloaded once by py-solc-x) and cache by source hash."""
    source = SOURCE.read_text()
    digest = hashlib.sha256((SOLC_VERSION + source).encode()).hexdigest()[:16]
    cache = BUILD_DIR / f"SupplyChain-{digest}.json"
    if cache.exists():
        return json.loads(cache.read_text())

    import solcx

    if SOLC_VERSION not in [str(v) for v in solcx.get_installed_solc_versions()]:
        solcx.install_solc(SOLC_VERSION)
    out = solcx.compile_source(source, output_values=["abi", "bin"], solc_version=SOLC_VERSION, optimize=True)
    artifact = next(v for k, v in out.items() if k.endswith(":SupplyChain"))
    BUILD_DIR.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"abi": artifact["abi"], "bin": artifact["bin"]}))
    return artifact


def _provider():
    url = os.environ.get("RPC_URL")
    if url:
        return Web3.HTTPProvider(url)
    from web3 import EthereumTesterProvider

    return EthereumTesterProvider()


@dataclass
class SupplyChain:
    w3: Web3
    contract: object
    accounts: dict[str, str]  # role name -> address

    @classmethod
    def deploy(cls) -> "SupplyChain":
        w3 = Web3(_provider())
        artifact = compile_contract()
        admin, manufacturer, transporter, retailer = w3.eth.accounts[:4]
        factory = w3.eth.contract(abi=artifact["abi"], bytecode=artifact["bin"])
        receipt = w3.eth.wait_for_transaction_receipt(factory.constructor().transact({"from": admin}))
        contract = w3.eth.contract(address=receipt.contractAddress, abi=artifact["abi"])
        chain = cls(w3, contract, {"admin": admin, "manufacturer": manufacturer, "transporter": transporter, "retailer": retailer})
        for role in ("manufacturer", "transporter", "retailer"):
            chain._send("admin", contract.functions.grantRole(chain.accounts[role], ROLES[role]))
        return chain

    # -- helpers -------------------------------------------------------------

    def _send(self, actor: str, fn):
        if actor not in self.accounts:
            raise ChainError(f"Unknown actor '{actor}'")
        try:
            tx = fn.transact({"from": self.accounts[actor]})
        except REVERTS as err:
            raise ChainError(self._decode(err)) from err
        return self.w3.eth.wait_for_transaction_receipt(tx)

    @staticmethod
    def _revert_data(err: Exception) -> str:
        """Find the custom-error selector as 0x-hex, whichever client raised the error."""
        candidates = [getattr(err, "data", None), *err.args]
        for c in candidates:
            if isinstance(c, (bytes, bytearray)):
                return "0x" + bytes(c).hex()
            if isinstance(c, str):
                if c.startswith("0x"):
                    return c
                # eth-tester: "execution reverted: b'\x7b\xfaK\x9f...'"
                start = c.find("b'") if "b'" in c else c.find('b"')
                if start != -1:
                    try:
                        return "0x" + ast.literal_eval(c[start:]).hex()
                    except (ValueError, SyntaxError):
                        pass
                idx = c.find("0x")
                if idx != -1:
                    return c[idx:]
        return ""

    @classmethod
    def _decode(cls, err: Exception) -> str:
        data = cls._revert_data(err).lower()
        for selector, msg in SELECTORS.items():
            if data.startswith(selector.lower()):
                return msg
        return "Transaction reverted"

    def _call(self, fn):
        try:
            return fn.call()
        except REVERTS as err:
            raise ChainError(self._decode(err)) from err

    # -- public API ----------------------------------------------------------

    @property
    def address(self) -> str:
        return self.contract.address

    def add_product(self, actor: str, name: str, origin: str, destination: str, carbon_grams: int) -> dict:
        receipt = self._send(actor, self.contract.functions.addProduct(name, origin, destination, int(carbon_grams)))
        event = self.contract.events.ProductAdded().process_receipt(receipt)[0]
        return {**self.get_product(event.args.id), "tx": Web3.to_hex(receipt.transactionHash)}

    def advance(self, actor: str, product_id: int) -> dict:
        receipt = self._send(actor, self.contract.functions.advance(int(product_id)))
        return {**self.get_product(product_id), "tx": Web3.to_hex(receipt.transactionHash)}

    def get_product(self, product_id: int) -> dict:
        p = self._call(self.contract.functions.getProduct(int(product_id)))
        return {
            "id": p[0],
            "name": p[1],
            "origin": p[2],
            "destination": p[3],
            "carbon_kg": p[4] / 1000,
            "manufacturer": p[5],
            "status": STATUSES[p[6]],
            "created_at": p[7],
        }

    def history(self, product_id: int) -> list[dict]:
        rows = self._call(self.contract.functions.getHistory(int(product_id)))
        names = {addr: role for role, addr in self.accounts.items()}
        return [{"status": STATUSES[s], "by": names.get(by, by), "at": at} for s, by, at in rows]

    def list_products(self) -> list[dict]:
        count = self.contract.functions.productCount().call()
        return [self.get_product(i) for i in range(count, 0, -1)]
