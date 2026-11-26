"""Acquire reference sources and datasets without checksums or retry loops."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile

from .paths import ROOT, MANIFEST

def read_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else []

def save_manifest(records):
    MANIFEST.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def request(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Project-Stephanus/0.1"}), timeout=90)

def download(url, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    aria2 = shutil.which("aria2c")
    if "raw-wiktextract-data.jsonl.gz" in url and aria2:
        subprocess.run([aria2, "--continue=true", "--split=8", "--max-connection-per-server=8",
                        "--min-split-size=16M", "--max-tries=1", "--check-integrity=false", "--file-allocation=none",
                        "--auto-file-renaming=false", "--enable-color=false", "--console-log-level=warn",
                        "--dir=" + str(destination.parent), "--out=" + destination.name, url], check=True)
        return destination
    with request(url) as response, destination.open("wb") as target:
        shutil.copyfileobj(response, target, length=1024 * 1024)
    return destination

def acquire(item):
    item = dict(item)
    destination = ROOT / item["local_path"]
    item.pop("error", None)
    restore_subset = item.pop("restore_subset", False)
    try:
        if item["method"] == "git":
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists() and restore_subset:
                commands = [["git", "init", str(destination)], ["git", "-C", str(destination), "remote", "add", "origin", item["url"]], ["git", "-C", str(destination), "fetch", "--depth", "1", "origin", item.get("revision") or "HEAD"], ["git", "-C", str(destination), "checkout", "--force", "--detach", "FETCH_HEAD"]]
            else:
                commands = [["git", "-c", "core.longpaths=true", "clone", "--depth", "1", "--single-branch", item["url"], str(destination)]]
            for command in commands:
                p = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
                if p.returncode:
                    raise RuntimeError(p.stderr[-1200:])
        else:
            download(item["url"], destination)
            if item.get("extract") or destination.name.endswith(".json.tgz"):
                if destination.suffix == ".zip":
                    with zipfile.ZipFile(destination) as archive:
                        archive.extractall(destination.parent)
                else:
                    with tarfile.open(destination, "r:gz") as archive:
                        archive.extractall(destination.parent, filter="data")
        item["status"] = "acquired"
    except Exception as exc:
        item["status"] = "unavailable"
        item["error"] = str(exc)
    item["acquired_at"] = datetime.now(timezone.utc).isoformat()
    return item

def fetch(group="all", only=None, workers=4, include_pruned=False):
    records = {r["id"]: r for r in read_manifest()}
    queue = []
    for item in records.values():
        if only:
            if item["id"] != only:
                continue
        elif group != "all" and item["group"] != group:
            continue
        state = item.get("storage_state")
        if state == "pruned" and not (only or include_pruned):
            continue
        restore_subset = state == "runtime_subset" and bool(only or include_pruned)
        if item["status"] == "acquired" and (ROOT / item["local_path"]).exists() and not restore_subset:
            continue
        queue.append({**item, "restore_subset": restore_subset})
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(acquire, item) for item in queue]
        for future in as_completed(futures):
            item = future.result()
            if item["status"] == "acquired":
                item.pop("storage_state", None)
            records[item["id"]] = item
            save_manifest(list(records.values()))
            print(item["status"], item["id"], item.get("error", "")[:220], flush=True)
    return list(records.values())

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", choices=["all", "sources", "data", "references"], default="all")
    parser.add_argument("--only")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--include-pruned", action="store_true")
    args = parser.parse_args()
    fetch(args.group, args.only, args.workers, args.include_pruned)
