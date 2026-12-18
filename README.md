# TrustCoin - Blockchain-Based Digital Currency for Transparent Charity

## Run (3 steps)
1. Install Python 3.9+ (check: `python --version`)
2. `pip install cryptography`
3. `python server.py`  -> browser opens at http://localhost:8000
   (If the browser does not open, type that address yourself.)

Optional self-test: `python test_core.py`  (should end with ALL TESTS PASSED)

## Files
- wallet.py      : key pairs + digital signatures (ECDSA secp256k1)
- blockchain.py  : blocks, SHA-256 hashing, proof-of-work, validation, tamper demo
- server.py      : built-in Python web server + API (no Flask needed, works offline)
- index.html     : the dashboard
- data.json      : created automatically (saved chain + wallets). Delete it for a fresh start.

## Dashboard highlights
- **Money flow at a glance:** one graph showing Donors -> Charities -> Beneficiaries. Thicker band = more money.
  Amber part of a charity = donation still held (not yet given out). Hover a band to see the exact amount.
- **Top cards:** TC donated, TC reached beneficiaries, TC still held by charities.
- **Remaining donations:** per charity account, how much is left (with the account address).
- If there are many visitors, small donors/beneficiaries are grouped as "Other donors" / "Other beneficiaries" so the graph stays readable.

## Exhibition demo script (about 2 minutes)
1. Click **Load demo data**. Show the 4 blocks and the green "Blockchain verified" banner.
2. Point at the **Money flow graph** first (10 seconds: left = donors, middle = charity, right = who received, amber = still held). Then open **Trace a charity**: "Donors gave X, the charity gave Y to these people. Everything is traceable."
3. Make a live donation: step 3 (Donate) -> **Mine block** -> watch a new block appear.
4. **Tamper demo**: pick Block #2, change the amount, click Tamper -> banner turns RED.
   Click **Restore original** -> green again.
   Then tick "Attacker also recalculates the hash" and tamper again: still detected (proof-of-work + broken links).
5. Closing line: "No one can quietly change a donation record - the chain catches it."

## Likely questions
- Why blockchain, not a normal database? A database admin can edit rows silently; here every change breaks hashes/signatures.
- Is the money real? No. TrustCoin (TC) is a simulation prototype; 1 TC can represent 1 PKR.
- What is proof-of-work? Miners must find a hash starting with "0000". It is cheap to verify but costly to redo, so rewriting history is impractical.
- What stops fake transactions? Each transaction is signed with the sender's private key; anyone verifies it with the public key (address).
- Limitations: one machine (not a distributed network); private keys are stored in data.json for demo purposes.
