#!/usr/bin/env python3
"""Download the TF.js runtime and the COCO-SSD lite model for the EmberCam SD card.

Usage:
    python fetch_models.py                 # writes ../sdcard/models/
    python fetch_models.py --out D:\\      # writes straight to the SD card root

Files written (under <out>/models/):
    tf.min.js                                 from npm @tensorflow/tfjs@4.22.0 (dist/tf.min.js)
    coco-ssd.min.js                           from npm @tensorflow-models/coco-ssd@2.2.3 (dist/coco-ssd.min.js)
    ssdlite_mobilenet_v2/model.json           from storage.googleapis.com/tfjs-models/savedmodel/
    ssdlite_mobilenet_v2/group1-shard*of*     weight shards listed in model.json

Only the Python standard library is used. npm tarballs are checked against the
sha512 "integrity" value the registry publishes.
"""
import argparse
import base64
import hashlib
import io
import json
import os
import sys
import tarfile
import urllib.request

NPM_FILES = [
    # (package, version, path inside tarball, output name)
    ("@tensorflow/tfjs", "4.22.0", "package/dist/tf.min.js", "tf.min.js"),
    ("@tensorflow-models/coco-ssd", "2.2.3", "package/dist/coco-ssd.min.js", "coco-ssd.min.js"),
]
MODEL_BASE = "https://storage.googleapis.com/tfjs-models/savedmodel/ssdlite_mobilenet_v2/"
MODEL_DIR = "ssdlite_mobilenet_v2"
UA = {"User-Agent": "embercam-fetch/1.0"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    print(f"  {len(data):>9,d} B  {path}")


def fetch_npm(pkg, ver, inner, out_path):
    meta = json.loads(get(f"https://registry.npmjs.org/{pkg}/{ver}"))
    tar_url = meta["dist"]["tarball"]
    integrity = meta["dist"].get("integrity", "")
    print(f"{pkg}@{ver}: {tar_url}")
    blob = get(tar_url)
    if integrity.startswith("sha512-"):
        want = base64.b64decode(integrity[7:])
        if hashlib.sha512(blob).digest() != want:
            sys.exit(f"integrity check failed for {pkg}@{ver}")
        print("  sha512 integrity OK")
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
        member = tf.getmember(inner)
        data = tf.extractfile(member).read()
    write(out_path, data)


def fetch_model(out_dir):
    print(f"model: {MODEL_BASE}model.json")
    mj = get(MODEL_BASE + "model.json")
    manifest = json.loads(mj)
    write(os.path.join(out_dir, "model.json"), mj)
    for group in manifest.get("weightsManifest", []):
        for p in group["paths"]:
            if "/" in p or "\\" in p or p.startswith("."):
                sys.exit(f"unexpected shard path {p!r}")
            write(os.path.join(out_dir, p), get(MODEL_BASE + p))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(here, "..", "sdcard"),
                    help="folder that becomes the SD card root (default: software/sdcard)")
    args = ap.parse_args()
    models = os.path.join(os.path.abspath(args.out), "models")
    for pkg, ver, inner, name in NPM_FILES:
        fetch_npm(pkg, ver, inner, os.path.join(models, name))
    fetch_model(os.path.join(models, MODEL_DIR))
    total = 0
    for root, _, files in os.walk(models):
        total += sum(os.path.getsize(os.path.join(root, f)) for f in files)
    print(f"done: {total/1e6:.1f} MB in {models}")


if __name__ == "__main__":
    main()
