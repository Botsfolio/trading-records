#!/usr/bin/env python3
"""Checks the Botsfolio trade log. Run it from a copy of https://github.com/botsfolio/trading-records:

    pip install cryptography
    python verify.py                 # every seal: signature, chain, file hashes, Bitcoin proof and outside timestamp
    python verify.py --prices 25     # also the newest 25 paper prices against Coinbase's public candles
    python verify.py --timestamps -1 # the timestamp authority's signature on every outside timestamp (needs openssl)

It trusts nothing in this repo on its own: the public key is compared with the one on botsfolio.com, Bitcoin blocks are
read from mempool.space, prices from Coinbase and outside timestamps are checked with openssl against the usual root
certificates. The server that writes the log uses this same file.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

KEY_URL = "https://botsfolio.com/.well-known/botsfolio-records.json"
BLOCKS = "https://mempool.space/api"
CANDLES = "https://api.exchange.coinbase.com"

OTS_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"
PENDING_TAG = bytes.fromhex("83dfe30d2ef90c8e")
BITCOIN_TAG = bytes.fromhex("0588960d73d71901")
_SHA256, _SHA1, _RIPEMD160, _APPEND, _PREPEND, _REVERSE, _HEXLIFY = 0x08, 0x02, 0x03, 0xf0, 0xf1, 0xf2, 0xf3
_WITH_ARG = (_APPEND, _PREPEND)


# ------------------------------------------------------------------ the OpenTimestamps proof format
def _varuint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7f
        n >>= 7
        out.append(b | 0x80 if n else b)
        if not n:
            return bytes(out)


def _varbytes(b: bytes) -> bytes:
    return _varuint(len(b)) + b


class Reader:
    def __init__(self, data: bytes) -> None:
        self.data, self.i = data, 0

    def take(self, n: int) -> bytes:
        if self.i + n > len(self.data):
            raise ValueError("the proof is cut short")
        out = self.data[self.i:self.i + n]
        self.i += n
        return out

    def varuint(self) -> int:
        value = shift = 0
        while True:
            b = self.take(1)[0]
            value |= (b & 0x7f) << shift
            if not b & 0x80:
                return value
            shift += 7

    def varbytes(self) -> bytes:
        return self.take(self.varuint())


def _apply(tag: int, arg: bytes, msg: bytes) -> bytes:
    if tag == _APPEND:
        return msg + arg
    if tag == _PREPEND:
        return arg + msg
    if tag == _SHA256:
        return hashlib.sha256(msg).digest()
    if tag == _SHA1:
        return hashlib.sha1(msg).digest()
    if tag == _RIPEMD160:
        return hashlib.new("ripemd160", msg).digest()
    if tag == _REVERSE:
        return msg[::-1]
    if tag == _HEXLIFY:
        return msg.hex().encode()
    raise ValueError(f"unknown step in the proof: {tag:#x}")


class Stamp:
    """A message, the attestations on it, and the steps that lead from it to further messages."""

    def __init__(self, msg: bytes) -> None:
        self.msg = msg
        self.attestations: list[tuple[bytes, bytes]] = []
        self.ops: dict[tuple[int, bytes], Stamp] = {}

    @classmethod
    def read(cls, r: Reader, msg: bytes, depth: int = 0) -> Stamp:
        if depth > 256:
            raise ValueError("the proof is too deep")
        stamp = cls(msg)

        def one(tag: int) -> None:
            if tag == 0:
                attestation = (r.take(8), r.varbytes())
                if attestation not in stamp.attestations:
                    stamp.attestations.append(attestation)
            else:
                arg = r.varbytes() if tag in _WITH_ARG else b""
                stamp.ops[(tag, arg)] = cls.read(r, _apply(tag, arg, msg), depth + 1)

        tag = r.take(1)[0]
        while tag == 0xff:
            one(r.take(1)[0])
            tag = r.take(1)[0]
        one(tag)
        return stamp

    def write(self) -> bytes:
        items = [b"\x00" + t + _varbytes(p) for t, p in sorted(self.attestations)]
        items += [bytes([t]) + (_varbytes(a) if t in _WITH_ARG else b"") + s.write() for (t, a), s in sorted(self.ops.items(), key=lambda kv: kv[0])]
        if not items:
            raise ValueError("an empty proof")
        return b"".join(b"\xff" + x for x in items[:-1]) + items[-1]

    def merge(self, other: Stamp) -> None:
        for a in other.attestations:
            if a not in self.attestations:
                self.attestations.append(a)
        for op, s in other.ops.items():
            if op in self.ops:
                self.ops[op].merge(s)
            else:
                self.ops[op] = s

    def walk(self) -> Iterator[Stamp]:
        yield self
        for s in self.ops.values():
            yield from s.walk()


def read_ots(data: bytes) -> tuple[bytes, Stamp]:
    r = Reader(data)
    if r.take(len(OTS_MAGIC)) != OTS_MAGIC or r.varuint() != 1 or r.take(1)[0] != _SHA256:
        raise ValueError("not an OpenTimestamps proof of a SHA-256")
    digest = r.take(32)
    return digest, Stamp.read(r, digest)


def write_ots(digest: bytes, stamp: Stamp) -> bytes:
    return OTS_MAGIC + _varuint(1) + bytes([_SHA256]) + digest + stamp.write()


def pending_calendars(stamp: Stamp) -> list[tuple[Stamp, str]]:
    return [(s, Reader(p).varbytes().decode()) for s in stamp.walk() for t, p in s.attestations if t == PENDING_TAG]


def bitcoin_blocks(stamp: Stamp) -> list[tuple[int, bytes]]:
    """(block height, the message that must equal that block's merkle root)."""
    return sorted((Reader(p).varuint(), s.msg) for s in stamp.walk() for t, p in s.attestations if t == BITCOIN_TAG)


# ------------------------------------------------------------------ RFC 3161 timestamps (seals/*.json.tsr)
# A public timestamp authority signs "this SHA-256 existed at this time" within seconds of a seal, so a seal's time
# doesn't rest on Botsfolio's clock alone (the Bitcoin proof completes hours later). The .tsr file is the authority's
# whole response, as it sent it. Only what is needed is read here, with the standard library; `openssl ts -verify`
# checks the authority's signature.
# Both chain to roots in the usual root certificate files, so `openssl ts -verify` checks them with no extra download.
TSA_URLS = ("http://timestamp.digicert.com", "http://timestamp.globalsign.com/tsa/r6advanced1")
_SHA256_ALG = bytes.fromhex("300d06096086480165030402010500")    # AlgorithmIdentifier: sha256, NULL parameters
_OID_SHA256 = bytes.fromhex("608648016503040201")
_OID_SIGNED_DATA = bytes.fromhex("2a864886f70d010702")
_OID_TST_INFO = bytes.fromhex("2a864886f70d0109100104")


def _tlv(tag: int, value: bytes) -> bytes:
    n = len(value)
    if n < 0x80:
        return bytes([tag, n]) + value
    size = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([tag, 0x80 | len(size)]) + size + value


def _der_int(n: int) -> bytes:
    """A non-negative INTEGER in its shortest form (a leading zero only where the sign bit would be set)."""
    return _tlv(0x02, n.to_bytes(max(1, (n.bit_length() + 8) // 8), "big"))


def tsa_request(digest: bytes, nonce: int) -> bytes:
    """TimeStampReq (RFC 3161): version 1, the SHA-256 to stamp, a nonce, and the authority's certificate asked for."""
    imprint = _tlv(0x30, _SHA256_ALG + _tlv(0x04, digest))
    return _tlv(0x30, _der_int(1) + imprint + _der_int(nonce) + _tlv(0x01, b"\xff"))


def _element(data: bytes, i: int) -> tuple[int, bytes, int]:
    """(tag, value, where the next element starts) of the DER element at i."""
    if i + 2 > len(data):
        raise ValueError("the timestamp is cut short")
    tag, n, i = data[i], data[i + 1], i + 2
    if tag & 0x1f == 0x1f:
        raise ValueError("the timestamp has a tag it shouldn't")
    if n & 0x80:
        k = n & 0x7f
        if not 1 <= k <= 4 or i + k > len(data):
            raise ValueError("the timestamp has a bad length")
        n, i = int.from_bytes(data[i:i + k], "big"), i + k
    if i + n > len(data):
        raise ValueError("the timestamp is cut short")
    return tag, data[i:i + n], i + n


def _items(data: bytes) -> list[tuple[int, bytes]]:
    out, i = [], 0
    while i < len(data):
        tag, value, i = _element(data, i)
        out.append((tag, value))
    return out


def _only(data: bytes, tag: int) -> bytes:
    t, value, end = _element(data, 0)
    if t != tag or end != len(data):
        raise ValueError("the timestamp isn't laid out as expected")
    return value


def _gen_time(value: bytes) -> datetime:
    text = value.decode("ascii")
    if not text.endswith("Z"):
        raise ValueError("the timestamp's time isn't in UTC")
    whole, _, frac = text[:-1].partition(".")
    at = datetime.strptime(whole, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)  # noqa: UP017 (older Pythons too)
    return at + timedelta(microseconds=int((frac + "000000")[:6])) if frac else at


def read_tsr(data: bytes) -> dict:
    """An RFC 3161 time-stamp response: `time` (when the authority says the hash existed, UTC), `imprint` (the SHA-256 it
    stamped), `nonce` and `token` (the signed part, for `openssl ts -verify -token_in`). Raises ValueError when it is
    not a granted SHA-256 timestamp."""
    resp = _items(_only(data, 0x30))
    if not resp or resp[0][0] != 0x30:
        raise ValueError("not a timestamp response")
    status = _items(resp[0][1])
    code = int.from_bytes(status[0][1], "big") if status and status[0][0] == 0x02 else -1
    if code not in (0, 1) or len(resp) < 2:
        raise ValueError(f"the timestamp authority didn't grant it (status {code})")
    token = resp[1]
    content = _items(token[1])
    if len(content) < 2 or content[0] != (0x06, _OID_SIGNED_DATA) or content[1][0] != 0xa0:
        raise ValueError("not a signed timestamp")
    signed = _items(_only(content[1][1], 0x30))
    encap = next((_items(v) for t, v in signed if t == 0x30), None)
    if not encap or encap[0] != (0x06, _OID_TST_INFO) or len(encap) < 2 or encap[1][0] != 0xa0:
        raise ValueError("the signed part isn't a timestamp")
    tst = _items(_only(_only(encap[1][1], 0x04), 0x30))
    if len(tst) < 5 or tst[2][0] != 0x30 or tst[4][0] != 0x18:
        raise ValueError("the timestamp's details aren't laid out as expected")
    alg, hashed = _items(tst[2][1])
    if _items(alg[1])[0] != (0x06, _OID_SHA256) or hashed[0] != 0x04:
        raise ValueError("the timestamp isn't of a SHA-256")
    nonce = next((int.from_bytes(v, "big") for t, v in tst[5:] if t == 0x02), None)
    return {"status": code, "time": _gen_time(tst[4][1]), "imprint": hashed[1], "nonce": nonce,
            "token": _tlv(token[0], token[1])}


def _root_certificates(exe: str) -> str | None:
    """A file of trusted root certificates for openssl: Python's default, openssl's own folder (also next to a Windows
    openssl such as Git's), or the usual Linux and macOS places."""
    candidates = [ssl.get_default_verify_paths().cafile or ""]
    try:
        out = subprocess.run([exe, "version", "-d"], capture_output=True, text=True, timeout=30).stdout
        folder = out.split('"')[1] if '"' in out else ""
    except (OSError, subprocess.SubprocessError, IndexError):
        folder = ""
    home = Path(exe).resolve().parent.parent / "ssl"
    for base in ([folder] if folder else []) + [str(home)]:
        candidates += [f"{base}/cert.pem", f"{base}/certs/ca-bundle.crt", f"{base}/certs/ca-certificates.crt"]
    candidates += ["/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt", "/etc/ssl/cert.pem"]
    return next((c for c in candidates if c and Path(c).is_file()), None)


def openssl_check(tsr: Path, data: Path) -> tuple[bool | None, str]:
    """`openssl ts -verify` of a .tsr against the file it stamps, with the authority's certificates from the token as
    the chain and the usual root certificates as trusted. (None, why) when it can't run here: no openssl, or no file of
    root certificates found."""
    exe = shutil.which("openssl")
    if exe is None:
        return None, "openssl isn't installed"
    cafile = _root_certificates(exe)
    if cafile is None:
        return None, "no file of trusted root certificates was found for openssl"

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([exe, *args], capture_output=True, text=True, timeout=60)

    try:
        with tempfile.TemporaryDirectory() as tmp:
            token, chain = Path(tmp) / "token.der", Path(tmp) / "chain.pem"
            run("ts", "-reply", "-in", str(tsr), "-token_out", "-out", str(token))
            if token.is_file():
                run("pkcs7", "-inform", "DER", "-in", str(token), "-print_certs", "-out", str(chain))
            extra = ["-untrusted", str(chain)] if chain.is_file() and chain.stat().st_size else []
            r = run("ts", "-verify", "-in", str(tsr), "-data", str(data), "-CAfile", cafile, *extra)
    except (OSError, subprocess.SubprocessError) as e:
        return None, f"openssl didn't run ({e})"
    said = (r.stdout + r.stderr).strip()
    if "Verification: OK" in said:
        return True, "OK"
    return False, said.splitlines()[-1] if said else f"openssl exited with {r.returncode}"


def same_day_round_trips(rows: list[dict]) -> list[dict]:
    """US positions opened and closed on the same day, from the sealed us-stocks rows: the day-trading portfolios'
    trades, and any other same-day round trip. Each: player, instrument, day, the opening row's seal and the closing
    fill's time. A corrected row counts with its newest numbers and the seal of its first version."""
    byid: dict[str, dict] = {}
    for r in sorted(rows, key=lambda x: int(x["seal"])):
        if r.get("kind") != "trade":
            continue
        old = byid.pop(r["corrects"], None) if r.get("corrects") else None
        byid[r["row_id"]] = {**r, "seal": old["seal"] if old else r["seal"]}
    groups: dict[tuple, list[dict]] = {}
    for r in byid.values():
        groups.setdefault((r["player"], r["instrument"], r["close_day"]), []).append(r)
    out = []
    for (player, instrument, day), trades in groups.items():
        pos, opened = 0.0, None
        for r in sorted(trades, key=lambda x: (x["time_utc"], int(x["seal"]))):
            q = float(r["quantity"] or 0) * (1 if r["side"] == "buy" else -1)
            if abs(pos) < 1e-9 and abs(q) > 1e-9:
                opened = r
            pos += q
            if opened is not None and abs(pos) < 1e-9:
                out.append({"player": player, "instrument": instrument, "day": day, "entry_seal": int(opened["seal"]),
                            "entry_time": opened["time_utc"], "exit_time": r["time_utc"]})
                opened = None
    return sorted(out, key=lambda x: (x["day"], x["exit_time"], x["player"]))


def order_check(trips: list[dict], outside: dict[int, datetime]) -> dict:
    """For each same-day round trip: was the seal holding its entry timestamped by an outside authority before the exit
    filled? `outside`: seal number -> the authority's time. Trips whose entry seal has no outside timestamp (seals from
    before they began) are counted apart."""
    ahead, late, before = [], [], 0
    for t in trips:
        stamped = outside.get(t["entry_seal"])
        if stamped is None:
            before += 1
            continue
        exit_at = datetime.strptime(t["exit_time"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)  # noqa: UP017
        (ahead if stamped < exit_at else late).append({**t, "entry_stamped": stamped.strftime("%Y-%m-%dT%H:%M:%SZ")})
    return {"ahead": len(ahead), "late": late, "before_outside_times": before}


# ------------------------------------------------------------------ the checks
def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "botsfolio-trade-log-verify"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read()


def block_merkle_root(height: int) -> str:
    block_hash = _get(f"{BLOCKS}/block-height/{height}").decode().strip()
    return json.loads(_get(f"{BLOCKS}/block/{block_hash}"))["merkle_root"]


def price_problem(row: dict) -> str | None:
    """A buy at the daily close with a time (00:00 UTC) equals that day's Coinbase close; a row with the day alone (at the
    daily close since the model update) is inside that day's Coinbase daily candle. A sell is inside its minute's candle."""
    if row["asset_type"] != "crypto":
        return None     # only cryptos have public Coinbase candles to compare with
    product = f"{row['instrument']}-{row['currency']}"
    day_only = len(row["time_utc"]) == 10
    fmt = "%Y-%m-%d" if day_only else "%Y-%m-%dT%H:%M:%SZ"
    at = datetime.strptime(row["time_utc"], fmt).replace(tzinfo=timezone.utc)  # noqa: UP017 (this file runs on older Pythons too)
    price = float(row["price"])
    size = 86400 if row["side"] == "buy" or day_only else 60
    start = at if day_only else (at - timedelta(days=1) if row["side"] == "buy" else at)
    end = start + timedelta(seconds=size)
    query = f"granularity={size}&start={start.strftime('%Y-%m-%dT%H:%M:%SZ')}&end={end.strftime('%Y-%m-%dT%H:%M:%SZ')}"
    candles = [c for c in json.loads(_get(f"{CANDLES}/products/{product}/candles?{query}")) if int(c[0]) == int(start.timestamp())]
    if not candles:
        return f"{row['row_id']}: Coinbase has no candle for {product} at {start:%Y-%m-%d %H:%M}"
    low, high, _open, close = (float(x) for x in candles[0][1:5])
    if day_only:
        if not low * (1 - 1e-6) <= price <= high * (1 + 1e-6):
            return f"{row['row_id']}: {product} {row['side']} at {price}, outside that day's {low} to {high}"
    elif row["side"] == "buy":
        if abs(price - close) > close * 1e-6:
            return f"{row['row_id']}: {product} buy at {price}, Coinbase's close was {close}"
    elif not low * (1 - 1e-6) <= price <= high * (1 + 1e-6):
        return f"{row['row_id']}: {product} sell at {price}, outside that minute's {low} to {high}"
    return None


def _same_row(sealed: dict | None, shown: dict) -> bool:
    """A row in latest.csv says exactly what its sealed file says. A file sealed before a column was added doesn't have
    it, so latest.csv shows that column empty for its rows."""
    if sealed is None or any(shown.get(k) != v for k, v in sealed.items()):
        return False
    return all(v == "" for k, v in shown.items() if k not in sealed)


def key_fingerprint(raw_public_key: bytes) -> str:
    return hashlib.sha256(raw_public_key).hexdigest()[:16]


def check(root: Path, *, site_key: str | None = None, read_blocks: bool = True, tsa_checks: int = 0) -> dict:
    """Every seal under `root`. `site_key` is the PEM public key published on botsfolio.com. `tsa_checks`: how many of the
    newest outside timestamps (.tsr) to check with openssl as well (-1: all). Every .tsr is read and its hash compared
    with its seal either way."""
    from cryptography.hazmat.primitives import serialization

    problems: list[str] = []
    pem = (root / "public-key.pem").read_text(encoding="utf-8")
    public = serialization.load_pem_public_key(pem.encode())
    signer = key_fingerprint(public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw))
    if site_key is not None and site_key.strip() != pem.strip():
        problems.append("public-key.pem is not the key published on botsfolio.com")

    previous, seals, published, held, anchored, waiting, newest_block = None, 0, 0, 0, 0, 0, None
    sealed_rows: dict[str, list[str]] = {}
    us_rows: list[dict] = []
    outside: dict[int, datetime] = {}
    stamped: list[tuple[Path, Path]] = []
    paths = sorted((root / "seals").glob("*.json"))
    for i, path in enumerate(paths, start=1):
        raw = path.read_bytes()
        seal = json.loads(raw)
        name = path.name
        seals += 1
        if seal.get("seq") != i:
            problems.append(f"{name}: expected seal number {i}, a seal is missing")
        if seal.get("previous_seal_sha256") != previous:
            problems.append(f"{name}: doesn't follow the seal before it")
        if seal.get("signer") != signer:
            problems.append(f"{name}: names a different key")
        previous = hashlib.sha256(raw).hexdigest()
        try:
            public.verify(base64.b64decode((root / "seals" / f"{name}.sig").read_text(encoding="utf-8")), raw)
        except Exception:
            problems.append(f"{name}: the signature doesn't match")
        for f in seal.get("files", []):
            on_disk = (root / f["path"]).exists()
            if not f.get("published") and not on_disk:     # sealed with its rows held back, and not published since
                held += 1
                continue
            data = (root / f["path"]).read_bytes() if on_disk else None
            if data is None or hashlib.sha256(data).hexdigest() != f["sha256"]:
                problems.append(f"{f['path']}: doesn't match seal {name}")
                continue
            published += 1
            for row in csv.DictReader(data.decode().splitlines()):
                if row.get("signer") != signer:
                    problems.append(f"{f['path']}: row {row.get('row_id')} names a different key")
                sealed_rows[row["row_id"]] = row
                if f.get("group") == "us-stocks":
                    us_rows.append(row)
        try:
            digest, stamp = read_ots((root / "seals" / f"{name}.ots").read_bytes())
            if digest.hex() != previous:
                problems.append(f"{name}.ots: is a proof of something else")
            found = False
            for height, msg in bitcoin_blocks(stamp) if read_blocks else []:
                if msg[::-1].hex() == block_merkle_root(height):
                    found, newest_block = True, height
                    break
                problems.append(f"{name}.ots: block {height} doesn't contain it")
            anchored, waiting = (anchored + 1, waiting) if found else (anchored, waiting + 1)
        except (OSError, ValueError) as e:
            problems.append(f"{name}.ots: {e}")
        tsr = root / "seals" / f"{name}.tsr"
        if tsr.exists():                    # an outside timestamp: seals from when they began
            try:
                t = read_tsr(tsr.read_bytes())
                if t["imprint"].hex() != previous:
                    problems.append(f"{name}.tsr: is a timestamp of something else")
                else:
                    outside[int(seal.get("seq", i))] = t["time"]
                    stamped.append((tsr, path))
            except (OSError, ValueError) as e:
                problems.append(f"{name}.tsr: {e}")

    for name in ("paper", "real-money", "battle", "copy-trading-battle", "gpt-battle", "korea-stocks", "india-stocks", "us-stocks", "crypto-perpetual",
                 "ai-vs-grid-bots", "congress-battle"):
        latest = root / name / "latest.csv"
        if latest.exists():
            for row in csv.DictReader(latest.read_text(encoding="utf-8").splitlines()):
                if not _same_row(sealed_rows.get(row["row_id"]), row):
                    problems.append(f"{name}/latest.csv: row {row['row_id']} isn't the sealed one")
    signed_ok, not_run = 0, None
    for tsr, path in (stamped if tsa_checks < 0 else stamped[len(stamped) - tsa_checks:] if tsa_checks else []):
        ok, why = openssl_check(tsr, path)
        if ok is None:
            not_run = why
            break
        if ok:
            signed_ok += 1
        else:
            problems.append(f"{tsr.name}: the timestamp authority's signature doesn't check out ({why})")
    first_outside = min(outside) if outside else None
    return {"problems": problems, "signer": signer, "seals": seals, "published": published, "held": held, "anchored": anchored,
            "waiting": waiting, "newest_block": newest_block, "outside": len(outside), "outside_from": first_outside,
            "outside_signed": signed_ok, "outside_not_run": not_run,
            "order": order_check(same_day_round_trips(us_rows), outside)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Checks the Botsfolio trade log.")
    ap.add_argument("--dir", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--prices", type=int, default=0, help="also check this many of the newest paper prices against Coinbase")
    ap.add_argument("--timestamps", type=int, default=25,
                    help="check the timestamp authority's signature on this many of the newest outside timestamps with openssl (-1: all)")
    args = ap.parse_args()
    root = Path(args.dir)

    site_key = None
    try:
        site_key = json.loads(_get(KEY_URL))["publicKeyPem"]
    except Exception as e:
        print(f"Couldn't read the key on botsfolio.com ({e}), so the key was not compared with it.")
    res = check(root, site_key=site_key, tsa_checks=args.timestamps)
    problems = res["problems"]

    latest = root / "paper" / "latest.csv"
    if args.prices and latest.exists():
        rows = [r for r in csv.DictReader(latest.read_text(encoding="utf-8").splitlines()) if not r["corrects"]][-args.prices:]
        for row in rows:
            if (p := price_problem(row)) is not None:
                problems.append(p)
            time.sleep(0.4)
        print(f"Paper prices checked against Coinbase: {len(rows)}")

    print(f"Key fingerprint: {res['signer']}" + (", same as botsfolio.com" if site_key else ""))
    print(f"Seals: {res['seals']}, each signed and chained to the one before")
    print(f"Files: {res['published']} published and matching, {res['held']} sealed with rows held back")
    print(f"Bitcoin: {res['anchored']} seals anchored" + (f", newest in block {res['newest_block']}" if res["newest_block"] else "") + f", {res['waiting']} waiting for a block")
    if res["outside"]:
        print(f"Outside timestamps: {res['outside']} seals, from seal {res['outside_from']:06d}, each for its seal's SHA-256")
        if res["outside_not_run"]:
            print(f"  Their signatures weren't checked: {res['outside_not_run']}. With openssl: openssl ts -verify -in seals/NNNNNN.json.tsr "
                  "-data seals/NNNNNN.json -CAfile <your root certificates> -untrusted <the certificates in the .tsr>")
        elif res["outside_signed"]:
            print(f"  Signatures checked with openssl: {res['outside_signed']} (the newest; --timestamps -1 checks all)")
    order = res["order"]
    if order["ahead"] or order["late"] or order["before_outside_times"]:
        print(f"Same-day US round trips: {order['ahead']} with the entry timestamped before the exit filled"
              + (f", {order['before_outside_times']} from before outside timestamps began" if order["before_outside_times"] else ""))
        for t in order["late"]:
            print(f"  Entry not timestamped before its exit: {t['player']} {t['instrument']} {t['day']}, entry in seal {t['entry_seal']:06d} "
                  f"timestamped {t['entry_stamped']}, exit filled {t['exit_time']}")
    for p in problems:
        print(f"PROBLEM: {p}")
    print("All checks passed." if not problems else f"{len(problems)} problem(s) found.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
