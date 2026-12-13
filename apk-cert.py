#!/usr/bin/env python3
"""Prints the SHA-256 of an APK's signing certificate (lowercase hex, no colons).

Reads the APK Signature Scheme v3 (or v2) block directly, so it needs no Android SDK:
the same value as apksigner's "Signer #1 certificate SHA-256 digest".
Split bundles (.apks, .xapk, .apkm: zip files of apks) are read through their base apk.
Usage: apk-cert.py <file>; exits 1 if no v2/v3 signature is found.
"""
import hashlib
import io
import os
import struct
import sys
import zipfile

V2, V3 = 0x7109871A, 0xF05368C0


def length_prefixed(buf, pos):
    n = struct.unpack_from("<I", buf, pos)[0]
    return buf[pos + 4:pos + 4 + n], pos + 4 + n


def certificate(data):
    magic = data.rfind(b"APK Sig Block 42")
    if magic < 0:
        return None
    size = struct.unpack_from("<Q", data, magic - 8)[0]
    pos, end = magic + 16 - size, magic - 8
    blocks = {}
    while pos < end:
        n, block_id = struct.unpack_from("<QI", data, pos)
        blocks[block_id] = data[pos + 12:pos + 8 + n]
        pos += 8 + n
    block = blocks.get(V3) or blocks.get(V2)
    if block is None:
        return None
    signers, _ = length_prefixed(block, 0)
    signer, _ = length_prefixed(signers, 0)
    signed_data, _ = length_prefixed(signer, 0)
    _, pos = length_prefixed(signed_data, 0)  # digests
    certs, _ = length_prefixed(signed_data, pos)
    cert, _ = length_prefixed(certs, 0)
    return cert


def base_apk(data):
    """The base apk of a split bundle: base.apk, else the apk without "split" or
    "config." in its name, else the largest apk."""
    try:
        bundle = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return None
    apks = [i for i in bundle.infolist() if i.filename.endswith(".apk")]
    if not apks:
        return None
    named = [i for i in apks if os.path.basename(i.filename) == "base.apk"] or \
            [i for i in apks if "split" not in i.filename and "config." not in i.filename]
    return bundle.read(max(named or apks, key=lambda i: i.file_size))


data = open(sys.argv[1], "rb").read()
cert = certificate(data)
if cert is None:
    inner = base_apk(data)
    cert = certificate(inner) if inner else None
if cert is None:
    sys.exit(f"{sys.argv[1]}: no APK Signature Scheme v2/v3 signature found")
print(hashlib.sha256(cert).hexdigest())
