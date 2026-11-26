"""Zero-dependency Singer tap extracting SaaSCity directories and listings via keyless MCP."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.request
from typing import Any

from . import __version__

DEFAULT_API_URL = "https://saascity.io"
MCP_PROTOCOL_VERSION = "2025-11-25"

STREAMS: dict[str, dict[str, Any]] = {
    "directories": {
        "tap_stream_id": "directories",
        "stream": "directories",
        "key_properties": ["domain"],
        "schema": {
            "type": "object",
            "properties": {
                "domain": {"type": ["string", "null"]},
                "name": {"type": ["string", "null"]},
                "dr": {"type": ["integer", "null"]},
                "linkType": {"type": ["string", "null"]},
                "pricing": {"type": ["string", "null"]},
                "category": {"type": ["string", "null"]},
                "badgeExchange": {"type": ["boolean", "null"]},
                "submitUrl": {"type": ["string", "null"]},
                "note": {"type": ["string", "null"]},
            },
        },
        "metadata": [
            {
                "breadcrumb": [],
                "metadata": {
                    "inclusion": "available",
                    "selected-by-default": True,
                    "table-key-properties": ["domain"],
                },
            }
        ],
    },
    "leaderboard": {
        "tap_stream_id": "leaderboard",
        "stream": "leaderboard",
        "key_properties": ["slug"],
        "schema": {
            "type": "object",
            "properties": {
                "slug": {"type": ["string", "null"]},
                "title": {"type": ["string", "null"]},
                "tagline": {"type": ["string", "null"]},
                "category": {"type": ["string", "null"]},
                "points": {"type": ["integer", "null"]},
                "pageUrl": {"type": ["string", "null"]},
                "websiteUrl": {"type": ["string", "null"]},
            },
        },
        "metadata": [
            {
                "breadcrumb": [],
                "metadata": {
                    "inclusion": "available",
                    "selected-by-default": True,
                    "table-key-properties": ["slug"],
                },
            }
        ],
    },
}

ABOUT_INFO: dict[str, Any] = {
    "name": "tap-saascity",
    "description": "Singer tap for SaaSCity (https://saascity.io) launch directory dataset and leaderboard via keyless MCP.",
    "version": __version__,
    "sdk_version": "0.0.0",
    "capabilities": ["catalog", "discover", "state", "about"],
    "settings": {
        "type": "object",
        "properties": {
            "api_url": {
                "type": "string",
                "default": DEFAULT_API_URL,
                "description": "Base URL for SaaSCity API (defaults to https://saascity.io).",
            },
            "category": {
                "type": ["string", "null"],
                "description": "Optional directory category filter (e.g. SaaS Tools, AI Tools, Developer Tools).",
            },
            "min_dr": {
                "type": "integer",
                "default": 0,
                "description": "Minimum Ahrefs Domain Rating filter (0-100).",
            },
            "dofollow_only": {
                "type": "boolean",
                "default": False,
                "description": "When true, extract only verified dofollow launch directories.",
            },
        },
    },
}


def call_mcp(api_url: str, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    endpoint = api_url.rstrip("/") + "/api/mcp"
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
            "User-Agent": f"tap-saascity/{__version__} (+https://saascity.io/mcp)",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        parsed = json.loads(resp.read().decode("utf-8"))
    if parsed.get("error"):
        raise RuntimeError(f"MCP error: {parsed['error']}")
    result = parsed.get("result") or {}
    return result.get("structuredContent") or {}


def emit(msg: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def selected_streams(catalog_path: str | None) -> set[str]:
    if not catalog_path:
        return set(STREAMS.keys())
    with open(catalog_path, "r", encoding="utf-8") as fh:
        cat = json.load(fh)
    chosen: set[str] = set()
    for entry in cat.get("streams", []):
        sid = entry.get("tap_stream_id") or entry.get("stream")
        if entry.get("selected") is True:
            chosen.add(sid)
            continue
        for m in entry.get("metadata", []):
            if m.get("breadcrumb") == [] and m.get("metadata", {}).get("selected") is True:
                chosen.add(sid)
    return chosen or set(STREAMS.keys())


def sync(config: dict[str, Any], catalog_path: str | None, state_path: str | None) -> None:
    api_url = str(config.get("api_url") or DEFAULT_API_URL)
    state: dict[str, Any] = {}
    if state_path:
        with open(state_path, "r", encoding="utf-8") as fh:
            state = json.load(fh)

    chosen = selected_streams(catalog_path)
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()

    if "directories" in chosen:
        sdef = STREAMS["directories"]
        emit({
            "type": "SCHEMA",
            "stream": "directories",
            "schema": sdef["schema"],
            "key_properties": sdef["key_properties"],
        })
        offset = 0
        limit = 50
        while True:
            args: dict[str, Any] = {"limit": limit, "offset": offset}
            if config.get("category"):
                args["category"] = config["category"]
            if int(config.get("min_dr") or 0) > 0:
                args["min_dr"] = int(config["min_dr"])
            if config.get("dofollow_only"):
                args["link_type"] = "dofollow"
            data = call_mcp(api_url, "find_launch_directories", args)
            rows = data.get("directories") or []
            for row in rows:
                emit({"type": "RECORD", "stream": "directories", "record": row, "time_extracted": now_iso})
            total = int(data.get("total") or 0)
            offset += len(rows)
            if not rows or offset >= total:
                break
        state.setdefault("bookmarks", {})["directories"] = {"last_synced_at": now_iso}

    if "leaderboard" in chosen:
        sdef = STREAMS["leaderboard"]
        emit({
            "type": "SCHEMA",
            "stream": "leaderboard",
            "schema": sdef["schema"],
            "key_properties": sdef["key_properties"],
        })
        data = call_mcp(api_url, "get_leaderboard", {"period": "all"})
        for row in data.get("listings") or []:
            emit({"type": "RECORD", "stream": "leaderboard", "record": row, "time_extracted": now_iso})
        state.setdefault("bookmarks", {})["leaderboard"] = {"last_synced_at": now_iso}

    emit({"type": "STATE", "value": state})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tap-saascity", description=ABOUT_INFO["description"])
    parser.add_argument("--version", action="version", version=f"tap-saascity {__version__}")
    parser.add_argument("-c", "--config", help="Path to Singer config JSON file.")
    parser.add_argument("--catalog", help="Path to Singer catalog JSON file.")
    parser.add_argument("-p", "--properties", help="Legacy alias for --catalog.")
    parser.add_argument("-s", "--state", help="Path to Singer state JSON file.")
    parser.add_argument("-d", "--discover", action="store_true", help="Emit Singer catalog JSON to stdout.")
    parser.add_argument("--about", action="store_true", help="Print plugin capabilities and settings.")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown", help="Output format for --about.")

    args = parser.parse_args(argv)

    if args.about:
        if args.format == "json":
            print(json.dumps(ABOUT_INFO, indent=2))
        else:
            print(f"# {ABOUT_INFO['name']} v{__version__}\n\n{ABOUT_INFO['description']}")
        return 0

    if args.discover:
        print(json.dumps({"streams": list(STREAMS.values())}, indent=2))
        return 0

    config: dict[str, Any] = {}
    if args.config:
        with open(args.config, "r", encoding="utf-8") as fh:
            config = json.load(fh)

    sync(config, args.catalog or args.properties, args.state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
