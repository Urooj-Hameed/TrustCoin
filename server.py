"""server.py - TrustCoin dashboard. Run:  python server.py   (opens http://localhost:8000)
Uses only Python's built-in web server - no Flask, works offline."""
import json, os, sys, threading, time, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from wallet import Wallet
from blockchain import Blockchain, SYSTEM, tx_message

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data.json")
LOCK = threading.Lock()
ROLES = ("donor", "charity", "beneficiary")
S = {"wallets": {}, "chain": Blockchain()}


# ---------- storage ----------
def save():
    if S["chain"].tamper_backup:          # never save a tampered chain
        return
    with open(DATA, "w") as f:
        json.dump({"wallets": [{"name": w.name, "role": w.role, "key": w.private_hex()}
                               for w in S["wallets"].values()],
                   "chain": S["chain"].to_dict()}, f)


def load():
    if os.path.exists(DATA):
        d = json.load(open(DATA))
        S["wallets"] = {w["name"]: Wallet(w["name"], w["role"], w["key"]) for w in d["wallets"]}
        S["chain"] = Blockchain.from_dict(d["chain"])


# ---------- helpers ----------
def find(name, role=None):
    w = S["wallets"].get(name)
    if not w:
        raise ValueError(f"Wallet '{name}' not found")
    if role and w.role != role:
        raise ValueError(f"'{name}' must be a {role}")
    return w


def amount_of(b):
    try:
        return int(b.get("amount"))
    except (TypeError, ValueError):
        raise ValueError("Amount must be a whole number")


def send(sender, receiver, amount, note):
    ts = int(time.time() * 1000)
    sig = sender.sign(tx_message(sender.address, receiver.address, amount, note, ts))
    S["chain"].add_transaction(sender.address, receiver.address, amount, note, ts, sig)


def new_wallet(name, role):
    name = (name or "").strip()
    if not name:
        raise ValueError("Name is required")
    if name in S["wallets"]:
        raise ValueError("A wallet with this name already exists")
    if role not in ROLES:
        raise ValueError("Invalid role")
    S["wallets"][name] = Wallet(name, role)


def mint(name, amount):
    w = find(name, "donor")
    S["chain"].add_transaction(SYSTEM, w.address, amount, "Funds added to wallet", int(time.time() * 1000), "")


# ---------- actions ----------
def a_wallet(b): new_wallet(b.get("name"), b.get("role"))
def a_fund(b): mint(b.get("to"), amount_of(b))
def a_donate(b): send(find(b.get("from"), "donor"), find(b.get("to"), "charity"), amount_of(b), b.get("note") or "Donation")
def a_disburse(b): send(find(b.get("from"), "charity"), find(b.get("to"), "beneficiary"), amount_of(b), b.get("note") or "Aid")
def a_mine(b): S["chain"].mine()


def a_quick(b):
    """One-click donation for visitors: wallet + funds + signed donation + mining."""
    charity = find(b.get("charity"), "charity")
    amount = amount_of(b)
    name = (b.get("name") or "").strip()
    if name not in S["wallets"]:
        new_wallet(name, "donor")
    donor = find(name, "donor")
    mint(name, amount)
    send(donor, charity, amount, b.get("note") or "Donation")
    S["chain"].mine()


def a_tamper(b):
    bc = S["chain"]
    bi, ti = int(b["block"]), int(b["tx"])
    if not (0 < bi < len(bc.chain)) or not (0 <= ti < len(bc.chain[bi].transactions)):
        raise ValueError("Block or transaction not found")
    bc.tamper(bi, ti, amount_of(b), bool(b.get("rehash")))


def a_restore(b): S["chain"].restore()


def a_reset(b):
    S["wallets"], S["chain"] = {}, Blockchain()


def a_demo(b):
    a_reset(b)
    for n, r in [("Ali Khan", "donor"), ("Sara Ahmed", "donor"), ("Hassan Raza", "donor"),
                 ("Noor Welfare Trust", "charity"),
                 ("Education Fund - Bilal", "beneficiary"), ("Medical Aid - Ayesha", "beneficiary"),
                 ("Ration Support - Family 12", "beneficiary")]:
        new_wallet(n, r)
    for n, amt in [("Ali Khan", 5000), ("Sara Ahmed", 3000), ("Hassan Raza", 8000)]:
        mint(n, amt)
    S["chain"].mine()
    T = "Noor Welfare Trust"
    for n, amt, note in [("Ali Khan", 1000, "Zakat"), ("Sara Ahmed", 2000, "Flood relief"), ("Hassan Raza", 500, "Sadqa")]:
        send(find(n), find(T), amt, note)
    S["chain"].mine()
    send(find(T), find("Education Fund - Bilal"), 1500, "School fees")
    send(find(T), find("Medical Aid - Ayesha"), 800, "Medicine")
    S["chain"].mine()


ACTIONS = {"wallet": a_wallet, "fund": a_fund, "donate": a_donate, "disburse": a_disburse,
           "mine": a_mine, "quick": a_quick, "tamper": a_tamper, "restore": a_restore, "reset": a_reset, "demo": a_demo}


def state():
    bc = S["chain"]
    return {"wallets": [{"name": w.name, "role": w.role, "address": w.address,
                         "balance": bc.balance(w.address), "available": bc.balance(w.address, True)}
                        for w in S["wallets"].values()],
            "blocks": [b.to_dict() for b in bc.chain], "pending": bc.pending,
            "validity": bc.validate(), "tampered": bc.tamper_backup is not None,
            "difficulty": bc.difficulty}


# ---------- http ----------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def reply(self, code, obj, ctype="application/json"):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/state":
            with LOCK:
                return self.reply(200, state())
        if self.path in ("/", "/index.html"):
            return self.reply(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        if self.path == "/logo.png" and os.path.exists(os.path.join(HERE, "logo.png")):
            return self.reply(200, open(os.path.join(HERE, "logo.png"), "rb").read(), "image/png")
        self.reply(404, {"error": "Not found"})

    def do_POST(self):
        name = self.path.replace("/api/", "", 1)
        if name not in ACTIONS:
            return self.reply(404, {"error": "Unknown action"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            with LOCK:
                ACTIONS[name](body)
                save()
            self.reply(200, {"ok": True})
        except ValueError as e:
            self.reply(400, {"error": str(e)})
        except KeyError as e:
            self.reply(400, {"error": f"Missing field: {e.args[0]}"})


if __name__ == "__main__":
    load()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    url = f"http://localhost:{port}"
    print(f"TrustCoin running at {url}  (Ctrl+C to stop)")
    threading.Timer(1, lambda: webbrowser.open(url)).start()
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
