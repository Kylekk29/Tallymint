from cryptography.hazmat.primitives.asymmetric import ec
import json,base64,pathlib
if pathlib.Path('owner/signing-key.json').exists():raise SystemExit('Existing key protected')
key=ec.generate_private_key(ec.SECP256R1()).private_numbers()
def b(n):return base64.urlsafe_b64encode(n.to_bytes(32,'big')).rstrip(b'=').decode()
pub=dict(kty='EC',crv='P-256',x=b(key.public_numbers.x),y=b(key.public_numbers.y))
open('public.json','w').write(json.dumps(pub))
p=pathlib.Path('owner/signing-key.json')
p.write_text(json.dumps(dict(pub,d=b(key.private_value))))
p.chmod(0o600)
