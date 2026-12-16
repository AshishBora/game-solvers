"""Shared helpers for puzzle-loop.com sites (task fetching, RLE decoding, scraping)."""

import json
from pathlib import Path
import re
import time
import urllib.request


def fetch_task_page(url, timeout=15):
    """Fetch `url` and return `(html, task_str)` from `var task = '...'`."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    task_match = re.search(r"task\s*=\s*['\"]([^'\"]+)['\"]", html)
    if not task_match:
        raise RuntimeError(f"Could not find task in {url}")
    return html, task_match.group(1)


def decode_rle_cells(rle, blank_val=0, extra_map=None):
    """Decode a puzzle-loop RLE string (`a..z` blank runs, `_` separator, digits) into a flat list."""
    cells = []
    for ch in rle:
        if "a" <= ch <= "z":
            cells.extend([blank_val] * (ord(ch) - ord("a") + 1))
        elif ch == "_":
            continue
        elif extra_map and ch in extra_map:
            cells.append(extra_map[ch])
        elif ch.isdigit():
            cells.append(int(ch))
        else:
            raise ValueError(f"Unknown RLE char: {ch!r}")
    return cells


def scrape_buckets(
    buckets,
    fetch_item_fn,
    out_path,
    target_per_bucket=3,
    max_attempts=15,
    sleep_sec=0.2,
):
    """Ensure `out_path` has `target_per_bucket` distinct items per `(size_id, label)` bucket."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scraped = json.loads(out_path.read_text()) if out_path.exists() else {}

    for size_id, label in buckets:
        bucket_list = scraped.setdefault(label, [])
        seen_tasks = {item["task"] for item in bucket_list}
        attempts = 0
        while len(bucket_list) < target_per_bucket and attempts < max_attempts:
            attempts += 1
            item = fetch_item_fn(size_id, label)
            if item["task"] in seen_tasks:
                time.sleep(sleep_sec)
                continue
            seen_tasks.add(item["task"])
            bucket_list.append(item)
            print(f"Added {label} #{len(bucket_list)}")
            time.sleep(sleep_sec)

    out_path.write_text(json.dumps(scraped, indent=2))
    total = sum(len(v) for v in scraped.values())
    print(f"Saved {total} puzzles across {len(scraped)} buckets to {out_path}")
    return scraped