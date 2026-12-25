"""The maker's side of an update: writes update.json, the signed paper that every installed desk checks before it takes a new version. The key stays on the maker's computer (BC_SIGN_KEY names its file)."""
import base64, hashlib, json, os, re, sys, time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
R=Path(__file__).resolve().parent.parent
def write(folder,version,key):
    k=Ed25519PrivateKey.from_private_bytes(base64.b64decode(Path(key).read_text().strip())); f=Path(folder)/"BackroomCrew-Setup.exe"; b=f.read_bytes()
    t=json.dumps(dict(version=version,file=f.name,size=len(b),sha256=hashlib.sha256(b).hexdigest(),day=time.strftime("%Y-%m-%d")))
    (Path(folder)/"update.json").write_text(json.dumps(dict(text=t,sig=base64.b64encode(k.sign(t.encode())).decode()),indent=1)); return base64.b64encode(k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).decode()
if __name__=="__main__":
    v=re.search(r'^VERSION="([\d.]+)"',(R/"better.py").read_text(encoding="utf-8"),re.M)[1]; p=write(sys.argv[1],v,os.environ["BC_SIGN_KEY"])
    if p not in (R/"update.py").read_text(encoding="utf-8"): raise SystemExit("this is not the key that installed desks know")
    print("update.json for",v)
