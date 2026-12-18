"""wallet.py - key pairs, digital signatures (ECDSA secp256k1)."""
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.exceptions import InvalidSignature

CURVE = ec.SECP256K1()


class Wallet:
    def __init__(self, name, role, private_hex=None):
        self.name, self.role = name, role
        if private_hex:
            self.private_key = ec.derive_private_key(int(private_hex, 16), CURVE)
        else:
            self.private_key = ec.generate_private_key(CURVE)
        self.public_key = self.private_key.public_key()

    @property
    def address(self):
        """Public key in hex = the wallet address everyone can see."""
        return self.public_key.public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint).hex()

    def private_hex(self):
        return format(self.private_key.private_numbers().private_value, "064x")

    def sign(self, message):
        return self.private_key.sign(message.encode(), ec.ECDSA(hashes.SHA256())).hex()


def verify_signature(address_hex, message, signature_hex):
    """True only if `signature_hex` was made by the private key of `address_hex`."""
    try:
        pub = ec.EllipticCurvePublicKey.from_encoded_point(CURVE, bytes.fromhex(address_hex))
        pub.verify(bytes.fromhex(signature_hex), message.encode(), ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, ValueError):
        return False


if __name__ == "__main__":
    w = Wallet("Donor", "donor")
    msg = "Donor sends 50 to Charity"
    sig = w.sign(msg)
    print("Original message valid:", verify_signature(w.address, msg, sig))
    print("Tampered message valid:", verify_signature(w.address, "Donor sends 5000 to Charity", sig))
