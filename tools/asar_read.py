"""Minimal Electron asar reader: list and extract files without external deps.

Layout: [uint32 pickle-len=4][uint32 header-pickle-size][uint32 json-len][json][data...]
The payload header is a JSON tree {files: {name: {offset, size} | {files: {...}}}}.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path


class Asar:
    def __init__(self, path: str):
        self.path = Path(path)
        with open(self.path, "rb") as f:
            head = f.read(16)
            (_a, header_pickle, _c, json_len) = struct.unpack("<4I", head)
            f.seek(16)
            raw = f.read(json_len)
        self.header = json.loads(raw.decode("utf-8"))
        self.base = 8 + header_pickle

    def walk(self, node=None, prefix=""):
        node = node or self.header
        for name, meta in node.get("files", {}).items():
            p = prefix + name
            if "files" in meta:
                yield from self.walk(meta, p + "/")
            else:
                yield p, meta

    def read(self, name: str) -> bytes:
        node = self.header
        for part in name.split("/"):
            node = node["files"][part]
        if "link" in node:
            return self.read(node["link"])
        off, size = int(node["offset"]), int(node["size"])
        with open(self.path, "rb") as f:
            f.seek(self.base + off)
            return f.read(size)


if __name__ == "__main__":
    asar = Asar(sys.argv[1])
    if len(sys.argv) == 2:
        for p, m in asar.walk():
            print(f"{m.get('size', 0):>10}  {p}")
    elif sys.argv[2] == "cat":
        sys.stdout.write(asar.read(sys.argv[3]).decode("utf-8", "replace"))