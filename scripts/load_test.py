#!/usr/bin/env python3
"""
Lightweight zero-dependency HTTP load-test baseline for laszershow.com.

Usage:
    python scripts/load_test.py --base-url http://127.0.0.1:8000 --requests 60 --concurrency 8
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import math
import sys
import time
import urllib.error
import urllib.request

DEFAULT_PATHS = (
    "/",
    "/laszercade/",
    "/focus/",
    "/lab/",
    "/metrics/",
    "/laszercade/api/cipher-shift/daily/?difficulty=normal",
    "/laszercade/api/leaderboard/bug-zapper/",
)


def percentile(sorted_values: list[float], pct: float) -> float:
    """Return the nearest-rank percentile from a non-empty sorted list of floats."""
    if not sorted_values:
        return 0.0
    idx = max(0, min(len(sorted_values) - 1, math.ceil((pct / 100.0) * len(sorted_values)) - 1))
    return sorted_values[idx]


def fetch_once(url: str, timeout: float = 10.0) -> tuple[int, float]:
    """Perform a single GET request and return (http_status, latency_ms)."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "laszershow-load-test/1.0 (monitoring)"},
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.read()
            status = resp.status
    except urllib.error.HTTPError as exc:
        status = exc.code
    except Exception:
        status = 0
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return status, elapsed_ms


def summarize_results(results: list[tuple[int, float]], total_seconds: float) -> dict:
    """Aggregate status counts, throughput, and p50/p95/p99 latencies."""
    total = len(results)
    ok = sum(1 for status, _ in results if 200 <= status < 400)
    errors = total - ok
    latencies = sorted(ms for _, ms in results)
    rps = round(total / max(total_seconds, 0.001), 2)
    return {
        "total": total,
        "ok": ok,
        "errors": errors,
        "error_rate_pct": round((errors / total) * 100.0, 2) if total else 0.0,
        "rps": rps,
        "p50_ms": round(percentile(latencies, 50), 1),
        "p95_ms": round(percentile(latencies, 95), 1),
        "p99_ms": round(percentile(latencies, 99), 1),
        "max_ms": round(latencies[-1], 1) if latencies else 0.0,
    }


def run_load_test(
    base_url: str,
    *,
    total_requests: int = 50,
    concurrency: int = 5,
    paths: tuple[str, ...] = DEFAULT_PATHS,
    timeout: float = 10.0,
) -> dict:
    """Execute concurrent GET requests cycling across key public endpoints."""
    base = base_url.rstrip("/")
    urls = [f"{base}{paths[i % len(paths)]}" for i in range(max(1, total_requests))]

    start = time.perf_counter()
    results: list[tuple[int, float]] = []
    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        futures = [pool.submit(fetch_once, url, timeout) for url in urls]
        for fut in as_completed(futures):
            results.append(fut.result())
    elapsed = time.perf_counter() - start
    return summarize_results(results, elapsed)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run a lightweight load-test baseline against laszershow.com.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="Target base URL")
    parser.add_argument("--requests", type=int, default=60, help="Total HTTP GET requests")
    parser.add_argument("--concurrency", type=int, default=8, help="Concurrent worker threads")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-request timeout in seconds")
    args = parser.parse_args(argv)

    print(
        f"Running load test: {args.requests} requests @ {args.concurrency} concurrency -> {args.base_url}"
    )
    summary = run_load_test(
        args.base_url,
        total_requests=args.requests,
        concurrency=args.concurrency,
        timeout=args.timeout,
    )
    print(
        f"Done: {summary['ok']}/{summary['total']} OK ({summary['error_rate_pct']}% errors) | "
        f"{summary['rps']} req/s | p50={summary['p50_ms']}ms p95={summary['p95_ms']}ms "
        f"p99={summary['p99_ms']}ms max={summary['max_ms']}ms"
    )
    return 0 if summary["errors"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
