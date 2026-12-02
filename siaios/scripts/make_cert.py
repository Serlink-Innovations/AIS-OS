"""Create a self-signed TLS cert so browsers allow the mic over the LAN.

    python scripts/make_cert.py 192.168.0.50 siaios.local

Your browser will warn once; accept it (or import certs/siaios.crt as trusted
on your phone/laptop to silence the warning).
"""
import datetime as dt
import ipaddress
import socket
import sys
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

out = Path(__file__).resolve().parent.parent / "certs"
out.mkdir(exist_ok=True)

names = sys.argv[1:] or [socket.gethostname()]
names += ["localhost", "127.0.0.1"]
alt = []
for n in dict.fromkeys(names):
    try:
        alt.append(x509.IPAddress(ipaddress.ip_address(n)))
    except ValueError:
        alt.append(x509.DNSName(n))

key = ec.generate_private_key(ec.SECP256R1())
subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "SIAIOS")])
now = dt.datetime.now(dt.timezone.utc)
cert = (
    x509.CertificateBuilder()
    .subject_name(subject).issuer_name(subject)
    .public_key(key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - dt.timedelta(minutes=5))
    .not_valid_after(now + dt.timedelta(days=825))
    .add_extension(x509.SubjectAlternativeName(alt), critical=False)
    .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
    .sign(key, hashes.SHA256())
)
(out / "siaios.key").write_bytes(key.private_bytes(
    serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
(out / "siaios.crt").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
print(f"Wrote {out / 'siaios.crt'} for: {', '.join(dict.fromkeys(names))}")
