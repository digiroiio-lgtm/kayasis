#!/usr/bin/env python3
"""Build the private /panel page (B2B partner discovery).

The panel data is encrypted with the password (PBKDF2-SHA256 + AES-256-GCM) so
that neither the public repo nor the page source contains readable data.

Usage:
    PANEL_PASSWORD='…' python3 scripts/build-panel.py path/to/panel-src.json
    # change the password / re-encrypt without the plaintext source:
    PANEL_OLD_PASSWORD='old' PANEL_PASSWORD='new' python3 scripts/build-panel.py --reuse

The password and the plaintext source are never written to the repo.
"""
import base64
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "scripts" / "panel-template.html"
OUT = ROOT / "panel" / "index.html"
ITER = 310_000


def main() -> int:
    pw = os.environ.get("PANEL_PASSWORD", "")
    if len(sys.argv) != 2 or not pw:
        print("usage: PANEL_PASSWORD=… python3 scripts/build-panel.py <panel-src.json>", file=sys.stderr)
        return 1
    if len(pw) < 10:
        print("PANEL_PASSWORD must be at least 10 characters", file=sys.stderr)
        return 1
    try:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    except ImportError:
        print("pip install cryptography", file=sys.stderr)
        return 1

    if sys.argv[1] == "--reuse":
        old = os.environ.get("PANEL_OLD_PASSWORD", "")
        m = re.search(r'<script id="payload" type="application/json">(.*?)</script>', OUT.read_text(encoding="utf-8"), re.S)
        if not old or not m:
            print("--reuse needs PANEL_OLD_PASSWORD and an existing panel/index.html", file=sys.stderr)
            return 1
        p = json.loads(m.group(1))
        d = lambda s: base64.b64decode(s)
        k = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=d(p["salt"]), iterations=p["iter"]).derive(old.encode())
        data = json.loads(AESGCM(k).decrypt(d(p["iv"]), d(p["ct"]), None))
    else:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    # Public site facts come from the site config so links always match the live pages.
    cfg = json.loads((ROOT / "locales/config.json").read_text(encoding="utf-8"))
    villas = json.loads((ROOT / "locales/villas.json").read_text(encoding="utf-8"))
    home = lambda c: "/" if c == cfg["defaultLocale"] else f"/{c}/"
    data["site"] = {
        "origin": cfg["origin"],
        "email": "sales@kayasisvillas.com",
        "whatsapp": villas["sales"]["whatsapp"] or "",
        "pages": {l["code"]: {"home": home(l["code"]), "partners": home(l["code"]) + l["partnerSlug"] + "/"} for l in cfg["locales"]},
    }
    for key in ("title", "targets", "categories", "markets", "sprints", "keywords", "seed", "outreach"):
        if key not in data:
            print(f"source is missing '{key}'", file=sys.stderr)
            return 1

    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
    ct = AESGCM(key).encrypt(iv, json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode(), None)
    b64 = lambda b: base64.b64encode(b).decode()
    payload = json.dumps({"v": 1, "iter": ITER, "salt": b64(salt), "iv": b64(iv), "ct": b64(ct)})

    html = TEMPLATE.read_text(encoding="utf-8")
    assert html.count("@@PAYLOAD@@") == 1
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html.replace("@@PAYLOAD@@", payload), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(data['seed'])} seed firms, {len(data['markets'])} markets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
