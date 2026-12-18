"""blockchain.py - blocks, hashing, proof-of-work, validation, tamper demo."""
import hashlib, json, time
from wallet import verify_signature

DIFFICULTY = 4          # block hash must start with this many zeros
SYSTEM = "SYSTEM"       # sender used when new TrustCoins are added (simulated deposit)


def tx_message(sender, receiver, amount, note, ts):
    return f"{sender}|{receiver}|{amount}|{note}|{ts}"


class Block:
    def __init__(self, index, transactions, previous_hash, timestamp=None, nonce=0, hash=None):
        self.index, self.transactions, self.previous_hash = index, transactions, previous_hash
        self.timestamp = time.time() if timestamp is None else timestamp
        self.nonce = nonce
        self.hash = hash or self.compute_hash()

    def compute_hash(self):
        data = json.dumps({"index": self.index, "timestamp": self.timestamp,
                           "transactions": self.transactions,
                           "previous_hash": self.previous_hash, "nonce": self.nonce},
                          sort_keys=True)
        return hashlib.sha256(data.encode()).hexdigest()

    def mine(self, difficulty):
        """Proof-of-work: change nonce until the hash starts with zeros."""
        prefix = "0" * difficulty
        while not self.hash.startswith(prefix):
            self.nonce += 1
            self.hash = self.compute_hash()

    def to_dict(self):
        return {"index": self.index, "timestamp": self.timestamp, "transactions": self.transactions,
                "previous_hash": self.previous_hash, "nonce": self.nonce, "hash": self.hash}


class Blockchain:
    def __init__(self, difficulty=DIFFICULTY):
        self.difficulty = difficulty
        self.pending = []
        self.chain = [Block(0, [], "0", timestamp=0.0)]   # genesis block
        self.tamper_backup = None

    # ---- balances -------------------------------------------------
    def balance(self, address, include_pending=False):
        txs = [t for b in self.chain for t in b.transactions]
        if include_pending:
            txs += self.pending
        return sum(t["amount"] for t in txs if t["receiver"] == address) - \
               sum(t["amount"] for t in txs if t["sender"] == address)

    # ---- transactions ---------------------------------------------
    def add_transaction(self, sender, receiver, amount, note, ts, signature):
        if not isinstance(amount, int) or amount <= 0:
            raise ValueError("Amount must be a positive whole number")
        if sender == receiver:
            raise ValueError("Sender and receiver must be different")
        if sender != SYSTEM:
            if not verify_signature(sender, tx_message(sender, receiver, amount, note, ts), signature):
                raise ValueError("Invalid digital signature - transaction rejected")
            if self.balance(sender, include_pending=True) < amount:
                raise ValueError("Insufficient balance")
        tx = {"sender": sender, "receiver": receiver, "amount": amount,
              "note": note, "timestamp": ts, "signature": signature}
        self.pending.append(tx)
        return tx

    # ---- mining ---------------------------------------------------
    def mine(self):
        if not self.pending:
            raise ValueError("No pending transactions to mine")
        block = Block(len(self.chain), list(self.pending), self.chain[-1].hash)
        block.mine(self.difficulty)
        self.chain.append(block)
        self.pending = []
        return block

    # ---- validation -----------------------------------------------
    def validate(self):
        """Returns {ok, block, reason}. 'block' = first bad block index."""
        prefix = "0" * self.difficulty
        bal = {}
        for i, b in enumerate(self.chain):
            if b.hash != b.compute_hash():
                return {"ok": False, "block": i, "reason": "Block data was changed (hash mismatch)"}
            if i == 0:
                continue
            if b.previous_hash != self.chain[i - 1].hash:
                return {"ok": False, "block": i, "reason": "Link to previous block is broken"}
            if not b.hash.startswith(prefix):
                return {"ok": False, "block": i, "reason": "Proof-of-work is invalid"}
            for t in b.transactions:
                if t["sender"] != SYSTEM and not verify_signature(
                        t["sender"], tx_message(t["sender"], t["receiver"], t["amount"],
                                                t["note"], t["timestamp"]), t["signature"]):
                    return {"ok": False, "block": i, "reason": "Digital signature does not match"}
                if t["sender"] != SYSTEM and bal.get(t["sender"], 0) < t["amount"]:
                    return {"ok": False, "block": i, "reason": "Sender spent more than they had"}
                bal[t["sender"]] = bal.get(t["sender"], 0) - t["amount"]
                bal[t["receiver"]] = bal.get(t["receiver"], 0) + t["amount"]
        return {"ok": True, "block": None, "reason": "All blocks verified"}

    # ---- tamper demo (exhibition) ---------------------------------
    def tamper(self, block_i, tx_i, new_amount, rehash=False):
        b = self.chain[block_i]
        t = b.transactions[tx_i]
        if self.tamper_backup is None:
            self.tamper_backup = (block_i, tx_i, t["amount"], b.hash)
        t["amount"] = new_amount
        if rehash:                       # attacker also recomputes the hash
            b.hash = b.compute_hash()

    def restore(self):
        if self.tamper_backup:
            bi, ti, amount, h = self.tamper_backup
            self.chain[bi].transactions[ti]["amount"] = amount
            self.chain[bi].hash = h
            self.tamper_backup = None

    # ---- save / load ----------------------------------------------
    def to_dict(self):
        return {"difficulty": self.difficulty, "pending": self.pending,
                "blocks": [b.to_dict() for b in self.chain]}

    @classmethod
    def from_dict(cls, d):
        bc = cls(d["difficulty"])
        bc.pending = d["pending"]
        bc.chain = [Block(x["index"], x["transactions"], x["previous_hash"],
                          x["timestamp"], x["nonce"], x["hash"]) for x in d["blocks"]]
        return bc
