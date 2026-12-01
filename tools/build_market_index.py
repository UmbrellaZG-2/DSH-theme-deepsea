"""Emit a format-1 plugin market index for DeepSea (docs/index.json).

The Discover page (experimental plugin-market bundle) reads one JSON index from any
static https host. We publish it from this repo's docs/ folder (GitHub raw / Pages)
and pin every plugin version to a git commit + the `theme` subdirectory, so the
install is reproducible.

    python tools/build_market_index.py                  # index for HEAD -> docs/index.json
    python tools/build_market_index.py --commit <sha> --timestamp <unix> --out <path>

`--commit` defaults to `git rev-parse HEAD`; `--timestamp` defaults to now.
"""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME = ROOT / "theme"
OUT = ROOT / "docs" / "index.json"


def _git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def _repo_https() -> str:
    url = _git("remote", "get-url", "origin")
    if url.startswith("git+") :
        url = url[4:]
    if url.endswith(".git"):
        url = url[:-4]
    return url


def _icon_data_uri() -> str:
    svg = (THEME / "icon.svg").read_bytes()
    return "data:image/svg+xml;base64," + base64.b64encode(svg).decode("ascii")


def build(commit: str, timestamp: int) -> dict:
    pkg = json.loads((THEME / "package.json").read_text(encoding="utf-8"))
    repo = _repo_https()
    return {
        "format": 1,
        "title": {"en": "DeepSea theme", "zh": "深海主题"},
        "description": {
            "en": "A deep-ocean animated theme for the DSH Web UI.",
            "zh": "为 DSH Web 界面换上动态深海舞台的皮肤。",
        },
        "plugins": [
            {
                "name": pkg["name"],
                "title": {"en": "DeepSea", "zh": "深海（DeepSea）"},
                "description": {
                    "en": "Full-viewport deep-ocean stage with a sonar star chart, bioluminescent jellyfish, rising bubbles and marine snow over a translucent teal palette. Toggle from the top-right badge; purely cosmetic, no network access.",
                    "zh": "整幅视口的深海舞台：声呐星图、发光水母、上升气泡与海雪，配半透明青蓝调色板。右上角按钮随时开关，纯视觉皮肤、不访问网络。",
                },
                "icon": _icon_data_uri(),
                "author": "DeepSea",
                "homepage": repo,
                "repository": {"url": repo},
                "versions": [
                    {
                        "version": pkg["version"],
                        "publishTimestamp": timestamp,
                        "source": {
                            "type": "git",
                            "url": repo,
                            "commit": commit,
                            "path": "theme",
                        },
                        "engines": {"dsh": pkg.get("engines", {}).get("dsh", "*")},
                    }
                ],
            }
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", default=None)
    ap.add_argument("--timestamp", type=int, default=None)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    commit = args.commit or _git("rev-parse", "HEAD")
    ts = args.timestamp if args.timestamp is not None else int(time.time())
    index = build(commit, ts)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    v = index["plugins"][0]["versions"][0]
    print(f"wrote {out.relative_to(ROOT)}  {index['plugins'][0]['name']}@{v['version']}  commit={commit}")


if __name__ == "__main__":
    main()
