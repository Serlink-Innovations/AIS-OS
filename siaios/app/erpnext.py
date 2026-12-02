"""ERPNext tools for SIAIOS: check and create Leads, nothing else.

All validation, duplicate checks and limits live in scripts/erpnext_lead.py, shared with the
CLI. lead_create also sits behind the confirmation gate in guard.py, so it only runs after
Kaleb says yes to the exact batch that was read back to him. The ERPNext keys are loaded
here, in process; the model never sees them.
"""
from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from .config import settings

sys.path.insert(0, str(settings.aios_root / "scripts"))
import erpnext_lead as engine  # noqa: E402

LEAD_SCHEMA = {
    "type": "object",
    "properties": {
        "leads": {
            "type": "array", "minItems": 1, "maxItems": engine.MAX_PER_RUN,
            "items": {
                "type": "object",
                "properties": {k: {"type": "string"} for k in engine.FIELDS},
                "required": ["evidence"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["leads"],
}
FIELD_HELP = (f"Fields: {', '.join(engine.FIELDS)}. Needs lead_name or company_name, one contact detail, "
              f"and evidence (where the lead came from). At most {engine.MAX_PER_RUN} per call.")


def _ok(data: Any) -> dict:
    return {"content": [{"type": "text", "text": json.dumps(data, indent=1, ensure_ascii=False)}]}


def _err(exc: Exception) -> dict:
    return {"content": [{"type": "text", "text": f"Error: {exc}"}], "is_error": True}


@tool("lead_check",
      "Read-only. Validate leads and check ERPNext for duplicates (Leads, Customers, Contacts) before "
      "creating anything. Run this first and read the result back to Kaleb. " + FIELD_HELP, LEAD_SCHEMA)
async def t_check(args: dict) -> dict:
    try:
        report = await asyncio.to_thread(engine.review, args.get("leads"), engine.ERPNext())
        return _ok({"leads": report, "ready": [r["label"] for r in report if r["ok"]]})
    except Exception as exc:  # noqa: BLE001
        return _err(exc)


@tool("lead_create",
      "Create new ERPNext Leads. Needs Kaleb's explicit yes in his next message for this exact batch "
      "(enforced in code). Every check from lead_check runs again; failing leads are skipped. Never "
      "edits or deletes. " + FIELD_HELP, LEAD_SCHEMA)
async def t_create(args: dict) -> dict:
    try:
        return _ok({"results": await asyncio.to_thread(engine.create, args.get("leads"), engine.ERPNext())})
    except Exception as exc:  # noqa: BLE001
        return _err(exc)


SERVER = create_sdk_mcp_server("erpnext", tools=[t_check, t_create])
READ_TOOLS = ["mcp__erpnext__lead_check"]
WRITE_TOOLS = ["mcp__erpnext__lead_create"]
