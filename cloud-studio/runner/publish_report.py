"""Publish an Al ver Runner report to the Cloud Studio API.

Configure ALVER_CLOUD_URL and ALVER_INGEST_TOKEN as environment secrets.
No exchange credentials are read or transmitted by this helper.
"""
import json
import os
import urllib.error
import urllib.request


def publish_report(kind: str, payload: dict) -> dict:
    base = os.environ.get("ALVER_CLOUD_URL", "").rstrip("/")
    token = os.environ.get("ALVER_INGEST_TOKEN", "")
    if not base or not token:
        raise RuntimeError("ALVER_CLOUD_URL and ALVER_INGEST_TOKEN are required")
    if kind not in {"research", "forecast", "portfolio"}:
        raise ValueError("Unsupported report kind")
    body = json.dumps({"kind": kind, "payload": payload}).encode("utf-8")
    if len(body) > 262144:
        raise ValueError("Report exceeds 256 KiB")
    request = urllib.request.Request(
        base + "/api/reports",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + token,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Cloud Studio returned HTTP {exc.code}: {detail}") from exc


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Publish a JSON report to Al ver Cloud Studio")
    parser.add_argument("kind", choices=("research", "forecast", "portfolio"))
    parser.add_argument("json_file")
    args = parser.parse_args()
    with open(args.json_file, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise SystemExit("Report JSON must contain an object")
    print(json.dumps(publish_report(args.kind, payload), ensure_ascii=False))
