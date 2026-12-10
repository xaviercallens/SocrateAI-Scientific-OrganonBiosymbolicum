#!/usr/bin/env python3
"""AI Agent MCP JSON-RPC 2.0 Quickstart for AureliaDB (`aurelia-mcp`).

Spawns `aurelia-mcp` over stdio and invokes `initialize`, `tools/list`,
`aurelia_hybrid_search`, `aurelia_graph_cypher`, and `aurelia_cal_lens_stats`.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def main() -> None:
    proc = subprocess.Popen(
        [sys.executable, "-m", "aureliadb.mcp_server", "--data-dir", str(DATA_DIR)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdin and proc.stdout
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "aurelia_hybrid_search",
                "arguments": {"query": "below chance clinical baseline D242", "top_k": 3},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "aurelia_graph_cypher",
                "arguments": {
                    "cypher": "MATCH (e:Experiment)-[:TESTED_ON]->(c:Cohort) WHERE e.outcome_class='POSITIVE' RETURN e.id, c.id;"
                },
            },
        },
    ]
    for req in requests:
        proc.stdin.write(json.dumps(req) + "\n")
        proc.stdin.flush()
        resp = json.loads(proc.stdout.readline())
        rid = resp["id"]
        if rid == 2:
            print(f"[id={rid}] MCP tools available ({len(resp['result']['tools'])}):", [t["name"] for t in resp["result"]["tools"]])
        elif rid in (3, 4):
            payload = json.loads(resp["result"]["content"][0]["text"])
            print(f"[id={rid}] MCP response:", json.dumps(payload, indent=2)[:500])
        else:
            print(f"[id={rid}] Server:", resp["result"]["serverInfo"])
    proc.stdin.close()
    proc.wait(timeout=10)


if __name__ == "__main__":
    main()
