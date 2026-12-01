from __future__ import annotations

import csv
import hashlib
import json
import mimetypes
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "fenbi_all_4059_逐题分析.csv"
ASSET_DIR = ROOT / "fenbi_all_assets"
MANIFEST_PATH = ROOT / "fenbi_all_asset_manifest.json"


def collect_urls() -> list[str]:
    urls: list[str] = []
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            for url in (row.get("资源URL") or "").split("；"):
                url = url.strip()
                if url and url not in urls:
                    urls.append(url)
    return urls


local = threading.local()


def session() -> requests.Session:
    if not hasattr(local, "session"):
        value = requests.Session()
        value.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Referer": "https://www.fenbi.com/",
        })
        local.session = value
    return local.session


def extension_for(url: str, content_type: str) -> str:
    content_type = (content_type or "").split(";", 1)[0].strip().lower()
    known = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/gif": ".gif",
        "image/webp": ".webp",
        "image/svg+xml": ".svg",
    }
    if content_type in known:
        return known[content_type]
    suffix = Path(urllib.parse.urlparse(url).path).suffix.lower()
    if suffix and len(suffix) <= 8:
        return suffix
    return mimetypes.guess_extension(content_type or "") or ".bin"


def fetch(url: str) -> dict:
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:20]
    last_error = ""
    for attempt in range(1, 4):
        try:
            response = session().get(url, timeout=30)
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            path = ASSET_DIR / f"{digest}{extension_for(url, content_type)}"
            if not path.exists() or path.stat().st_size == 0:
                path.write_bytes(response.content)
            return {
                "url": url,
                "local_path": f"fenbi_all_assets/{path.name}",
                "content_type": content_type.split(";", 1)[0].strip().lower(),
                "bytes": len(response.content),
                "status": response.status_code,
                "attempts": attempt,
            }
        except Exception as exc:
            last_error = repr(exc)
            time.sleep(0.4 * attempt)
    return {
        "url": url,
        "local_path": None,
        "content_type": None,
        "bytes": 0,
        "status": None,
        "attempts": 3,
        "error": last_error,
    }


def main() -> None:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    urls = collect_urls()
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = {pool.submit(fetch, url): url for url in urls}
        for index, future in enumerate(as_completed(futures), 1):
            results.append(future.result())
            if index % 100 == 0 or index == len(urls):
                print(f"downloaded {index}/{len(urls)}")
    order = {url: index for index, url in enumerate(urls)}
    results.sort(key=lambda item: order[item["url"]])
    MANIFEST_PATH.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    failures = [item for item in results if not item.get("local_path")]
    print(json.dumps({
        "urls": len(urls),
        "successful": len(results) - len(failures),
        "failed": len(failures),
        "bytes": sum(item.get("bytes", 0) for item in results),
        "failures": failures[:10],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
