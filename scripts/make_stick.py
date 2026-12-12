#!/usr/bin/env python3
"""Make a Morral stick. Run on any Linux computer with internet; only Python 3 is needed.

    python3 scripts/make_stick.py --folder OUT [--model NAME] [--words FILE]
    sudo python3 scripts/make_stick.py --device /dev/sdX [--model NAME] [--words FILE]

--folder puts the stick's files in a folder (to check them, or copy by hand).
--device erases that USB stick, formats it (ext4, labeled MORRAL) and copies the files there.
Models are listed in scripts/models.txt; the first one is the default. Downloads are kept in
./cache and checked against the SHA-256 fingerprints pinned there. --words puts the group's own
word list on the stick as palabras.txt (see stick/palabras.txt for the format).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CACHE = Path(os.environ.get("MORRAL_CACHE", REPO / "cache"))
TAILS_UID = 1000   # the amnesia user, so the stick's owner on Tails can write palabras.txt


def catalog() -> dict[str, dict]:
    out = {}
    listing = Path(os.environ.get("MORRAL_MODELS", REPO / "scripts" / "models.txt"))
    for line in listing.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name, file, url, digest, *args = line.split()
        base = next((a[len("base="):] for a in args if a.startswith("base=")), None)
        out[name] = {"file": file, "url": url, "sha256": digest, "base": base,
                     "args": [a for a in args if not a.startswith("base=")]}
    return out


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(item: dict) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / item["file"]
    if not dest.exists():
        print(f"Downloading {item['file']}")
        part = dest.with_suffix(dest.suffix + ".part")
        with urllib.request.urlopen(item["url"], timeout=60) as r, open(part, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        part.rename(dest)
    got = sha256(dest)
    if got != item["sha256"]:
        dest.unlink()
        sys.exit(f"{item['file']} does not match its pinned fingerprint ({got}). Deleted; try again, "
                 "and if it fails twice don't use this source.")
    print(f"{item['file']}  sha256 {got}")
    return dest


def assemble(out: Path, model_name: str, words: Path | None = None, sign: Path | None = None) -> None:
    items = catalog()
    if model_name not in items or model_name == "engine":
        sys.exit(f"No model called {model_name}. Choose one of: {', '.join(n for n in items if n != 'engine')}")
    engine, model = fetch(items["engine"]), fetch(items[model_name])
    out.mkdir(parents=True, exist_ok=True)
    for sub in ("engine", "models", "app"):
        (out / sub).mkdir(exist_ok=True)
    shutil.copyfile(engine, out / "engine" / engine.name)
    (out / "engine" / engine.name).chmod(0o755)
    print(f"Copying {model.name}")
    shutil.copyfile(model, out / "models" / model.name)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(REPO / "morral", out / "app" / "morral", ignore=ignore, dirs_exist_ok=True)
    shutil.copytree(REPO / "vendor" / "comun", out / "app" / "comun", ignore=ignore, dirs_exist_ok=True)
    shutil.copyfile(REPO / "stick" / "run.py", out / "app" / "run.py")
    for name in ("abrir-morral", "Abrir Morral.desktop", "LEEME.txt", "palabras.txt"):
        shutil.copyfile(REPO / "stick" / name, out / name)
    if words:
        shutil.copyfile(words, out / "palabras.txt")
    (out / "abrir-morral").chmod(0o755)
    (out / "Abrir Morral.desktop").chmod(0o755)
    config = {"name": model_name, "engine": engine.name, "model": model.name, "context": 8192,
              "args": items[model_name]["args"], "no_think": model_name == "qwen3-4b"}
    if items[model_name]["base"]:
        config["base"] = items[model_name]["base"]
    (out / "morral.json").write_text(json.dumps(config, indent=1) + "\n")
    for old in ("SHA256SUMS", "SHA256SUMS.sig", "allowed_signers"):
        (out / old).unlink(missing_ok=True)
    if sign:
        pub = Path(str(sign) + ".pub").read_text().split()
        (out / "allowed_signers").write_text(f'comun namespaces="comun-release" {pub[0]} {pub[1]}\n')
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name not in ("SHA256SUMS", "SHA256SUMS.sig"))
    (out / "SHA256SUMS").write_text("".join(f"{sha256(p)}  {p.relative_to(out)}\n" for p in files))
    if sign:
        subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-n", "comun-release", "-f", str(sign),
                        str(out / "SHA256SUMS")], check=True)
        print("Signed with", run("ssh-keygen", "-lf", str(sign) + ".pub").split()[1])
    print(f"Done: {out} ({sum(p.stat().st_size for p in files) // 1_000_000} MB)")


def run(*cmd: str) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def make_device(device: str, model_name: str, words: Path | None = None, sign: Path | None = None) -> None:
    if os.geteuid() != 0:
        sys.exit("Formatting a stick needs root: run with sudo.")
    dev = Path(device)
    name = dev.name
    if not dev.is_block_device() or Path(f"/sys/block/{name}/removable").read_text().strip() != "1":
        sys.exit(f"{device} is not a removable disk. Give the whole stick, like /dev/sdb, not a partition.")
    mounted = [line for line in run("lsblk", "-nro", "MOUNTPOINT", device).splitlines() if line.strip()]
    if mounted:
        sys.exit(f"{device} is mounted at {', '.join(mounted)}. Unmount it first.")
    size = run("lsblk", "-dnro", "SIZE,MODEL", device).strip()
    print(f"\n{device}: {size}\nEverything on it will be erased.")
    if input(f"Type {device} to continue: ").strip() != device:
        sys.exit("Stopped; nothing was changed.")
    run("wipefs", "-a", device)
    run("parted", "-s", device, "mklabel", "gpt", "mkpart", "MORRAL", "ext4", "1MiB", "100%")
    run("udevadm", "settle")
    part = device + ("p1" if name[-1].isdigit() else "1")
    run("mkfs.ext4", "-F", "-q", "-L", "MORRAL", "-E", f"root_owner={TAILS_UID}:{TAILS_UID}", part)
    mount = Path(tempfile.mkdtemp(prefix="morral-stick-"))
    run("mount", part, str(mount))
    try:
        assemble(mount, model_name, words, sign)
        for path in [mount, *mount.rglob("*")]:
            os.chown(path, TAILS_UID, TAILS_UID, follow_symlinks=False)
        print("Syncing (this can take a few minutes on a slow stick)…")
        run("sync")
    finally:
        run("umount", str(mount))
        mount.rmdir()
    print(f"The stick is ready. Unplug {device} and hand it over with its LEEME.txt.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    where = ap.add_mutually_exclusive_group(required=True)
    where.add_argument("--folder", type=Path)
    where.add_argument("--device")
    ap.add_argument("--model", default=[n for n in catalog() if n != "engine"][0])
    ap.add_argument("--words", type=Path, help="the group's word list, copied to the stick as palabras.txt")
    ap.add_argument("--sign", type=Path, help="an SSH private key to sign SHA256SUMS with (see README)")
    args = ap.parse_args()
    if args.words and not args.words.is_file():
        sys.exit(f"{args.words} is not a file.")
    if args.folder:
        assemble(args.folder, args.model, args.words, args.sign)
    else:
        make_device(args.device, args.model, args.words, args.sign)


if __name__ == "__main__":
    main()
