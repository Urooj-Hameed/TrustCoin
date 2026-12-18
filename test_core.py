"""Quick self-test:  python test_core.py"""
import time
from wallet import Wallet
from blockchain import Blockchain, SYSTEM, tx_message

bc = Blockchain()
d, c, b = Wallet("D", "donor"), Wallet("C", "charity"), Wallet("B", "beneficiary")

def send(s, r, amt, note="x"):
    ts = int(time.time() * 1000)
    bc.add_transaction(s.address, r.address, amt, note, ts, s.sign(tx_message(s.address, r.address, amt, note, ts)))

bc.add_transaction(SYSTEM, d.address, 1000, "deposit", 1, "")
bc.mine()
send(d, c, 400); bc.mine()
send(c, b, 150); bc.mine()
assert bc.balance(d.address) == 600 and bc.balance(c.address) == 250 and bc.balance(b.address) == 150
assert bc.validate()["ok"], "fresh chain must be valid"
for name, fn in [("overspend", lambda: send(d, c, 99999)), ("zero", lambda: send(d, c, 0))]:
    try: fn(); raise SystemExit(f"FAIL: {name} accepted")
    except ValueError: pass
ts = int(time.time() * 1000)                        # forged signature (signed by wrong wallet)
try:
    bc.add_transaction(d.address, c.address, 10, "x", ts, c.sign(tx_message(d.address, c.address, 10, "x", ts)))
    raise SystemExit("FAIL: forged signature accepted")
except ValueError: pass
bc.tamper(2, 0, 4000); v = bc.validate()
assert not v["ok"] and v["block"] == 2, v; print("tamper detected:", v)
bc.restore(); assert bc.validate()["ok"]
bc.tamper(2, 0, 4000, rehash=True); v = bc.validate()
assert not v["ok"], v; print("tamper+rehash detected:", v)
bc.restore(); assert bc.validate()["ok"]
bc2 = Blockchain.from_dict(bc.to_dict()); assert bc2.validate()["ok"]
print("ALL TESTS PASSED")
