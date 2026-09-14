#!/usr/bin/env python3
"""Antigravity MCP Server — Bridge for Claude Code in VS Code.

Exposes native MCP tools to Claude Code for:
- Querying the Notion Homelab Documentation Hub
- Monitoring & controlling the 6 Control Center instances (LAN & Cloud)
- Triggering Homelab actions via CC API
- Real-time infra diagnostics (Cloudflare Worker & LAN heartbeats)
- Claude quota & token monitoring
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from typing import Any

SERVER_INFO = {"name": "antigravity", "version": "1.0.0"}
PROTOCOL_VERSION = "2024-11-05"

NOTION_ENV_PATH = "/home/frederic/Documents/Dev/notion-organizer/.env"
CC_LOCAL_URL = "http://192.168.0.89:3990"
CC_FREEBOX_URL = "http://192.168.0.94:3990"
CC_AUTH_HEADER = "Basic ZnJlZGVyaWM6ZmNrZ3dyaHFxMg=="
CC_BYPASS_HEADER = "ateris-cc-bypass-2026"

HUB_PAGE_URL = "https://app.notion.com/p/Documentation-Homelab-Projets-IA-Claude-Knowledge-Base-3db19172619281d1a9c3eaab3d06145e"
HUB_SECTIONS = {
    "01_homelab_infra": {
        "title": "🖥️ 01. Homelab & Infrastructure Multi-Machines",
        "url": "https://app.notion.com/p/01-Homelab-Infrastructure-Multi-Machines-3db19172619281aeb732c522f1da8b94", "id": "3db19172-6192-81ae-b732-c522f1da8b94"
    },
    "02_control_center": {
        "title": "🎛️ 02. Control Center (CC)",
        "url": "https://app.notion.com/p/02-Control-Center-CC-3db19172619281eea4fbefd5010d6cec", "id": "3db19172-6192-81ee-a4fb-efd5010d6cec"
    },
    "03_site_ateris": {
        "title": "🌐 03. Site Ateris & CV 2026",
        "url": "https://app.notion.com/p/03-Site-Ateris-CV-2026-3db19172619281dab563d21354346677", "id": "3db19172-6192-81da-b563-d21354346677"
    },
    "04_ia_mcp": {
        "title": "🤖 04. Écosystème IA, Claude Manager & MCP",
        "url": "https://app.notion.com/p/04-cosyst-me-IA-Claude-Manager-MCP-3db191726192817d9bcade337c718909", "id": "3db19172-6192-817d-9bca-de337c718909"
    },
    "05_security_backups": {
        "title": "🛡️ 05. Sécurité, Backups & Maintenance",
        "url": "https://app.notion.com/p/05-S-curit-Backups-Maintenance-3db19172619281c193aced0af24e9646", "id": "3db19172-6192-81c1-93ac-ed0af24e9646"
    },
    "06_satellites": {
        "title": "📦 06. Projets & Services Satellites",
        "url": "https://app.notion.com/p/06-Projets-Services-Satellites-3db191726192811583d7e377d54dd949", "id": "3db19172-6192-8115-83d7-e377d54dd949"
    },
    "07_learnings": {
        "title": "🧠 07. Base de Connaissances & Retours d'Expérience",
        "url": "https://app.notion.com/p/07-Base-de-Connaissances-Retours-d-Exp-rience-3db1917261928110b6dfe3e24e03f468", "id": "3db19172-6192-8110-b6df-e3e24e03f468"
    },
    "08_runbooks_incidents": {
        "title": "🚨 08. Runbooks, Incidents & Résolution de Problèmes",
        "url": "https://app.notion.com/p/08-Runbooks-Incidents-R-solution-de-Probl-mes-3db1917261928153a7cfedf6f5c2bf93", "id": "3db19172-6192-8153-a7cf-edf6f5c2bf93"
    }
}


def _get_notion_token() -> str | None:
    if "NOTION_TOKEN" in os.environ:
        return os.environ["NOTION_TOKEN"]
    if os.path.exists(NOTION_ENV_PATH):
        try:
            with open(NOTION_ENV_PATH, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("NOTION_TOKEN="):
                        val = line.split("=", 1)[1].strip()
                        return val.strip("\"'")
        except Exception:
            pass
    return None


def _http_get(url: str, headers: dict | None = None, timeout: float = 3.0) -> Any:
    req_headers = {"Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except Exception as e:
        return {"error": str(e)}


def _http_post(url: str, body: dict | None = None, headers: dict | None = None, timeout: float = 5.0) -> Any:
    req_headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    data = json.dumps(body).encode("utf-8") if body is not None else b"{}"
    req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except Exception as e:
        return {"error": str(e)}


# -------------------------------------------------------------
# TOOLS IMPLEMENTATIONS
# -------------------------------------------------------------

def tool_get_hub_index(_args: dict) -> dict:
    """Returns the index of all documentation sections on Notion."""
    return {
        "hub_title": "📚 Documentation Homelab, Projets & IA (Claude Knowledge Base)",
        "hub_url": HUB_PAGE_URL,
        "sections": HUB_SECTIONS
    }


def tool_check_cc_fleet(_args: dict) -> dict:
    """Checks the health and status of all 6 Control Center instances."""
    ips = [
        ("Vivobook", "192.168.0.89"),
        ("Freebox VM", "192.168.0.94"),
        ("Toshiba", "192.168.0.57"),
        ("Synology NAS", "192.168.0.10"),
        ("Raspberry Pi nano2", "192.168.0.95"),
        ("Oracle Cloud ARM", "88.96.59.82"),
    ]
    results = {}
    for name, ip in ips:
        url = f"http://{ip}:3990/api/health"
        res = _http_get(url, timeout=2.0)
        if "error" in res:
            results[name] = {"ip": ip, "status": "UNREACHABLE", "error": res["error"]}
        else:
            results[name] = {
                "ip": ip,
                "status": "UP",
                "profile": res.get("profile"),
                "version": res.get("version"),
                "uptime": res.get("uptime")
            }
    return {"fleet": results}


def tool_trigger_cc_action(args: dict) -> dict:
    """Triggers an action on Control Center (default: Vivobook or Freebox)."""
    action_id = args.get("action_id")
    target = args.get("target", "vivobook").lower()
    base_url = CC_FREEBOX_URL if target == "freebox" else CC_LOCAL_URL
    url = f"{base_url}/api/actions/{action_id}"
    headers = {
        "Authorization": CC_AUTH_HEADER,
        "X-CC-Bypass": CC_BYPASS_HEADER
    }
    res = _http_post(url, body={}, headers=headers, timeout=10.0)
    return {"action_id": action_id, "target": target, "result": res}


def tool_get_infra_heartbeat(_args: dict) -> dict:
    """Queries external infrastructure health from Cloudflare worker."""
    url = "https://infra-status.frederic-6a5.workers.dev/api/health"
    res = _http_get(url, timeout=5.0)
    return {"cloudflare_infra_status": res}


def tool_search_notion(args: dict) -> dict:
    """Performs a search query on the Notion workspace."""
    query = args.get("query", "")
    token = _get_notion_token()
    if not token:
        return {"error": "NOTION_TOKEN missing in environment"}
    url = "https://api.notion.com/v1/search"
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": "2022-06-28"
    }
    payload = {"query": query, "page_size": 10}
    res = _http_post(url, body=payload, headers=headers, timeout=10.0)
    results = []
    for item in res.get("results", []):
        title = ""
        if "properties" in item and "title" in item["properties"]:
            t_obj = item["properties"]["title"].get("title", [])
            if t_obj:
                title = t_obj[0].get("plain_text", "")
        elif "title" in item:
            t_obj = item.get("title", [])
            if t_obj:
                title = t_obj[0].get("plain_text", "")
        results.append({
            "id": item.get("id"),
            "object": item.get("object"),
            "title": title or "(sans titre)",
            "url": item.get("url")
        })
    return {"query": query, "matches": results}


TOOLS = [
    {
        "name": "antigravity_get_hub_index",
        "description": "Retourne l'index et les URLs Notion de toutes les sections de la documentation technique Homelab, Projets et IA.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "antigravity_check_cc_fleet",
        "description": "Scanne et retourne l'état de santé en temps réel des 6 instances Control Center (Vivobook, Freebox, Toshiba, Synology, RPi, Oracle).",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "antigravity_trigger_cc_action",
        "description": "Déclenche une action shell ou de déploiement sur le Control Center via son API.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action_id": {"type": "string", "description": "L'identifiant de l'action CC (ex: 'site_ateris_deploy_freebox')"},
                "target": {"type": "string", "enum": ["vivobook", "freebox"], "description": "Machine cible (défaut: vivobook)"}
            },
            "required": ["action_id"]
        }
    },
    {
        "name": "antigravity_get_infra_heartbeat",
        "description": "Récupère l'état de santé externe global de l'infrastructure homelab depuis le Cloudflare Worker.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "antigravity_search_notion",
        "description": "Effectue une recherche en temps réel dans l'espace Notion de Frédéric Suretat via l'API officielle.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Terme ou sujet à rechercher sur Notion"}
            },
            "required": ["query"]
        }
    }
]

DISPATCH = {
    "antigravity_get_hub_index": tool_get_hub_index,
    "antigravity_check_cc_fleet": tool_check_cc_fleet,
    "antigravity_trigger_cc_action": tool_trigger_cc_action,
    "antigravity_get_infra_heartbeat": tool_get_infra_heartbeat,
    "antigravity_search_notion": tool_search_notion,
}


def _handle_request(req: dict) -> dict | None:
    method = req.get("method")
    req_id = req.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "notifications/initialized":
        return None

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        fn = DISPATCH.get(name)
        if not fn:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Tool '{name}' inconnu"},
            }
        try:
            res = fn(args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}]
                },
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "isError": True,
                    "content": [{"type": "text", "text": f"Erreur d'exécution de {name}: {e}"}],
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Méthode '{method}' non supportée"},
    }


def _read_message() -> dict | None:
    line = sys.stdin.readline()
    if not line:
        return None
    line = line.strip()
    if not line:
        return _read_message()
    if line.lower().startswith("content-length:"):
        try:
            length = int(line.split(":", 1)[1].strip())
        except ValueError:
            return None
        while True:
            sep = sys.stdin.readline()
            if sep in ("", "\r\n", "\n"):
                break
        body = sys.stdin.read(length)
        return json.loads(body)
    return json.loads(line)


def _write_message(msg: dict) -> None:
    out = json.dumps(msg, ensure_ascii=False)
    sys.stdout.write(out + "\n")
    sys.stdout.flush()


def main() -> None:
    while True:
        try:
            req = _read_message()
            if req is None:
                break
            resp = _handle_request(req)
            if resp is not None:
                _write_message(resp)
        except (KeyboardInterrupt, BrokenPipeError):
            break
        except Exception as e:
            sys.stderr.write(f"[antigravity_mcp] Erreur: {e}\n")
            sys.stderr.flush()


if __name__ == "__main__":
    main()
