"""Reusable rate-limited Amap (Gaode) Web Service API CLI for travel & retreat planning.

Security:
  - Reads AMAP_WEB_API_KEY from environment or ~/.env (UTF-8 BOM safe).
  - Never prints or logs the API key.

Rate limiting:
  - Uses time.monotonic() to enforce <= 2.0 req/s (personal free key QPS limit is ~3 QPS).
  - Retries transient 5xx or CUQPS_HAS_EXCEEDED_THE_LIMIT (10021) errors with exponential backoff.

Subcommands:
  probe    Resolve candidate venues, driving/transit routes from origin, and nearby dining POIs.
  transfer Measure point-to-point driving distances/durations for "Origin->Destination" pairs.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


class RateLimitError(RuntimeError):
    """Raised when Amap QPS or daily quota limits persist after retries."""


class AmapClient:
    BASE_URL = "https://restapi.amap.com"
    MIN_INTERVAL_SEC = 0.52  # ~1.92 QPS, safely below Amap personal 3 QPS ceiling

    def __init__(self, api_key: str) -> None:
        self._key = api_key
        self._last_call = 0.0

    def _throttle(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_call
        if elapsed < self.MIN_INTERVAL_SEC:
            time.sleep(self.MIN_INTERVAL_SEC - elapsed)
        self._last_call = time.monotonic()

    def get(self, endpoint: str, params: dict[str, Any], max_retries: int = 3) -> dict[str, Any]:
        q = {**params, "key": self._key, "output": "JSON"}
        url = f"{self.BASE_URL}{endpoint}?{urllib.parse.urlencode(q)}"
        safe_url = f"{self.BASE_URL}{endpoint}"

        for attempt in range(max_retries + 1):
            self._throttle()
            req = urllib.request.Request(url, headers={"User-Agent": "TravelRetreatPlanner/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")[:300]
                if exc.code == 429 or exc.code >= 500:
                    if attempt < max_retries:
                        wait = 1.5 * (2**attempt)
                        print(f"[retry {attempt+1}] HTTP {exc.code} on {safe_url}, sleeping {wait:.1f}s", file=sys.stderr)
                        time.sleep(wait)
                        continue
                    raise RateLimitError(f"HTTP {exc.code} on {safe_url} (limit ~2 QPS): {body}") from exc
                raise RuntimeError(f"HTTP {exc.code} on {safe_url}: {body}") from exc

            if data.get("status") == "1":
                return data

            infocode = str(data.get("infocode", ""))
            info = str(data.get("info", "UNKNOWN"))
            if infocode == "10021" and attempt < max_retries:
                wait = 1.5 * (2**attempt)
                print(f"[retry {attempt+1}] Amap QPS limit ({infocode}) on {safe_url}, sleeping {wait:.1f}s", file=sys.stderr)
                time.sleep(wait)
                continue
            if infocode in ("10021", "10003"):
                raise RateLimitError(f"Amap rate/quota limit on {safe_url}: {info} ({infocode})")
            raise RuntimeError(f"Amap API error on {safe_url}: {info} ({infocode})")

        raise RateLimitError(f"Exhausted retries on {safe_url}")

    def find_poi(self, keyword: str, city: str) -> dict[str, Any] | None:
        data = self.get(
            "/v3/place/text",
            {"keywords": keyword, "city": city, "citylimit": "true", "offset": 3, "page": 1, "extensions": "all"},
        )
        pois = data.get("pois") or []
        return pois[0] if pois else None

    def driving_route(self, origin_loc: str, dest_loc: str) -> dict[str, Any]:
        data = self.get(
            "/v3/direction/driving",
            {"origin": origin_loc, "destination": dest_loc, "strategy": 10, "extensions": "base"},
        )
        route = data.get("route", {})
        paths = route.get("paths") or []
        first = paths[0] if paths else {}
        return {
            "distance_km": round(int(first.get("distance", 0)) / 1000, 1) if first.get("distance") else None,
            "duration_min": round(int(first.get("duration", 0)) / 60) if first.get("duration") else None,
            "tolls_cny": first.get("tolls"),
            "taxi_cost_cny": route.get("taxi_cost"),
        }

    def transit_route(self, origin_loc: str, dest_loc: str, city: str) -> dict[str, Any]:
        data = self.get(
            "/v3/direction/transit/integrated",
            {"origin": origin_loc, "destination": dest_loc, "city": city, "strategy": 0},
        )
        transits = data.get("route", {}).get("transits") or []
        if not transits:
            return {"available": False}
        best = transits[0]
        lines: list[str] = []
        for seg in best.get("segments", []):
            for bl in seg.get("bus", {}).get("buslines") or []:
                if bl.get("name"):
                    lines.append(bl["name"])
            rw = seg.get("railway", {})
            if rw.get("name"):
                lines.append(f"铁路:{rw['name']}")
        return {
            "available": True,
            "duration_min": round(int(best.get("duration", 0)) / 60) if best.get("duration") else None,
            "cost_cny": best.get("cost"),
            "walking_m": best.get("walking_distance"),
            "lines": lines,
        }

    def nearby_dining(self, location: str, radius_m: int, limit: int = 5) -> list[dict[str, Any]]:
        data = self.get(
            "/v3/place/around",
            {
                "location": location,
                "types": "050000",
                "radius": radius_m,
                "sortrule": "weight",
                "offset": limit,
                "page": 1,
                "extensions": "all",
            },
        )
        out = []
        for p in data.get("pois") or []:
            biz = p.get("biz_ext") or {}
            out.append(
                {
                    "name": p.get("name"),
                    "type": p.get("type"),
                    "distance_m": p.get("distance"),
                    "address": p.get("address"),
                    "rating": biz.get("rating") if isinstance(biz, dict) else None,
                    "cost": biz.get("cost") if isinstance(biz, dict) else None,
                }
            )
        return out


def load_amap_key() -> str:
    key = os.environ.get("AMAP_WEB_API_KEY", "").strip()
    if key:
        return key
    env_file = Path.home() / ".env"
    if env_file.exists():
        for raw_line in env_file.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            line = raw_line.strip().lstrip("\ufeff")
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "AMAP_WEB_API_KEY":
                val = v.strip().strip('"').strip("'")
                if val:
                    return val
    raise RuntimeError("AMAP_WEB_API_KEY not found in environment or ~/.env")


def cmd_probe(args: argparse.Namespace, client: AmapClient) -> None:
    origin_poi = client.find_poi(args.origin, args.city)
    if not origin_poi or not origin_poi.get("location"):
        raise RuntimeError(f"Could not resolve origin POI: {args.origin}")
    origin_loc = origin_poi["location"]

    report: dict[str, Any] = {
        "origin": {"query": args.origin, "name": origin_poi.get("name"), "location": origin_loc},
        "venues": [],
    }
    for venue in args.venues:
        entry: dict[str, Any] = {"query": venue}
        try:
            poi = client.find_poi(venue, args.city)
            if not poi or not poi.get("location"):
                entry["error"] = "POI not found"
            else:
                loc = poi["location"]
                biz = poi.get("biz_ext") or {}
                entry.update(
                    {
                        "name": poi.get("name"),
                        "adname": poi.get("adname"),
                        "address": poi.get("address"),
                        "location": loc,
                        "tel": poi.get("tel"),
                        "rating": biz.get("rating") if isinstance(biz, dict) else None,
                        "cost": biz.get("cost") if isinstance(biz, dict) else None,
                        "driving": client.driving_route(origin_loc, loc),
                        "transit": client.transit_route(origin_loc, loc, args.city),
                        "nearby_dining": client.nearby_dining(loc, args.radius, limit=5),
                    }
                )
        except Exception as exc:
            entry["error"] = str(exc)
        report["venues"].append(entry)

    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Saved Amap probe report to {args.out} ({len(report['venues'])} venues)")
    else:
        print(text)


def cmd_transfer(args: argparse.Namespace, client: AmapClient) -> None:
    rows = []
    for pair in args.pairs:
        if "->" not in pair:
            raise ValueError(f"Pair must use 'Origin->Destination' format: {pair}")
        orig, dest = [s.strip() for s in pair.split("->", 1)]
        op = client.find_poi(orig, args.city)
        dp = client.find_poi(dest, args.city)
        if not op or not dp:
            rows.append({"from_query": orig, "to_query": dest, "error": "POI not found"})
            continue
        dr = client.driving_route(op["location"], dp["location"])
        rows.append({"from": op.get("name"), "to": dp.get("name"), **dr})
    text = json.dumps(rows, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Saved transfer report to {args.out} ({len(rows)} pairs)")
    else:
        print(text)


def main() -> int:
    parser = argparse.ArgumentParser(description="Rate-limited Amap Web Service API CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_probe = sub.add_parser("probe", help="Probe venues from an origin")
    p_probe.add_argument("--origin", required=True, help="Origin POI keyword")
    p_probe.add_argument("--city", default="北京", help="City name")
    p_probe.add_argument("--radius", type=int, default=8000, help="Nearby dining radius (m)")
    p_probe.add_argument("--out", help="Output JSON path")
    p_probe.add_argument("venues", nargs="+", help="Venue keywords")

    p_tr = sub.add_parser("transfer", help="Measure point-to-point driving pairs")
    p_tr.add_argument("--city", default="北京", help="City name")
    p_tr.add_argument("--out", help="Output JSON path")
    p_tr.add_argument("pairs", nargs="+", help="Pairs formatted as 'Origin->Destination'")

    args = parser.parse_args()
    client = AmapClient(load_amap_key())
    if args.cmd == "probe":
        cmd_probe(args, client)
    else:
        cmd_transfer(args, client)
    return 0


if __name__ == "__main__":
    sys.exit(main())
