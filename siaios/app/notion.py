"""Notion tools for SIAIOS: search, read, and create-or-update without duplicates.

Rules enforced in code (not left to the model):
- One write path: notion_upsert. Before creating, it looks for a page with the
  same title under the same parent (case, spacing and punctuation ignored).
  If one exists it updates that page instead of making another.
- Appends skip paragraphs the page already has; identical rewrites are no-ops.
- Nothing is ever archived or deleted, except old body blocks during an explicit
  "replace" (sub-pages and databases inside the page are never touched).
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import unicodedata
import urllib.error
import urllib.request
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from .config import settings

log = logging.getLogger("siaios.notion")

API = "https://api.notion.com/v1/"
VERSION = "2022-06-28"
MAX_TEXT = 1900  # Notion caps a rich text item at 2000 chars

# Friendly names for the places SIAIOS writes to (from references/notion-api.md).
TARGETS = {
    "sales_wiki": ("database", "18db33a9-6fcc-809b-a8fa-c64c18b24990"),
    "meeting_notes": ("database", "18db33a9-6fcc-80bb-877f-da2b83c091ff"),
    "projects": ("database", "18db33a9-6fcc-80bc-815a-fd6aa9d3fa42"),
    "client_deployments": ("database", "416b33a9-6fcc-81f4-ad98-e2a82a1f0c6a"),
    "outreach_scripts": ("page", "412b33a9-6fcc-8113-baf3-d0bafd898b8a"),
}

_write_lock = asyncio.Lock()  # two quick requests can't both "not find" and both create


class NotionError(RuntimeError):
    pass


# --------------------------------------------------------------------- HTTP

def _call(path: str, body: dict | None = None, method: str = "GET") -> dict:
    if not settings.notion_key:
        raise NotionError("NOTION_API_KEY is not set in the AIOS .env")
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {settings.notion_key}",
                 "Notion-Version": VERSION, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        try:
            detail = json.loads(detail).get("message", detail)
        except ValueError:
            pass
        raise NotionError(f"Notion {e.code}: {detail}") from None


async def call(path: str, body: dict | None = None, method: str = "GET") -> dict:
    return await asyncio.to_thread(_call, path, body, method)


async def paginate(path: str, body: dict | None = None, method: str = "GET", limit: int = 1000) -> list[dict]:
    out: list[dict] = []
    cursor = None
    while True:
        if method == "GET":
            sep = "&" if "?" in path else "?"
            p = f"{path}{sep}page_size=100" + (f"&start_cursor={cursor}" if cursor else "")
            res = await call(p)
        else:
            b = dict(body or {}, page_size=100)
            if cursor:
                b["start_cursor"] = cursor
            res = await call(path, b, method)
        out += res.get("results", [])
        cursor = res.get("next_cursor")
        if not res.get("has_more") or len(out) >= limit:
            return out


# --------------------------------------------------------------------- helpers

def norm(title: str) -> str:
    """Title identity: ignore case, accents, punctuation, and spacing."""
    t = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return " ".join(t.split())


def page_id(ref: str) -> str:
    """Accepts a bare id (with or without dashes) or a notion.so URL."""
    ref = re.split(r"[?#]", ref.strip())[0]  # drop ?v=<view id> and anchors
    m = re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", ref, re.I)
    if m:
        raw = m.group(0).replace("-", "")
    else:
        runs = re.findall(r"[0-9a-f]{32,}", ref.rsplit("/", 1)[-1].replace("-", ""), re.I)
        if not runs:
            raise NotionError(f"'{ref}' is not a Notion id, URL, or known target ({', '.join(TARGETS)})")
        raw = runs[-1][-32:]  # the id is the last 32 hex chars of the URL slug
    raw = raw.lower()
    return f"{raw[:8]}-{raw[8:12]}-{raw[12:16]}-{raw[16:20]}-{raw[20:]}"


def plain(rich: list[dict]) -> str:
    # Notion's responses carry plain_text; blocks we build only have text.content.
    return "".join(r.get("plain_text") or r.get("text", {}).get("content", "") for r in rich or [])


def title_of(page: dict) -> str:
    for prop in page.get("properties", {}).values():
        if prop.get("type") == "title":
            return plain(prop["title"])
    return ""


def _rich(text: str) -> list[dict]:
    """Split long text and honour **bold** so headings and labels survive."""
    out = []
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        for j in range(0, len(part), MAX_TEXT):
            chunk = part[j:j + MAX_TEXT]
            if chunk:
                out.append({"type": "text", "text": {"content": chunk},
                            "annotations": {"bold": i % 2 == 1}})
    return out or [{"type": "text", "text": {"content": ""}}]


def markdown_to_blocks(md: str) -> list[dict]:
    blocks: list[dict] = []
    lines = md.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            lang = s[3:].strip() or "plain text"
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            blocks.append({"type": "code", "code": {"rich_text": _rich("\n".join(code)), "language": lang
                           if lang in {"python", "javascript", "bash", "json", "sql", "markdown"} else "plain text"}})
        elif not s:
            pass
        elif s in {"---", "***"}:
            blocks.append({"type": "divider", "divider": {}})
        elif m := re.match(r"^(#{1,3})\s+(.*)", s):
            kind = f"heading_{len(m.group(1))}"
            blocks.append({"type": kind, kind: {"rich_text": _rich(m.group(2))}})
        elif m := re.match(r"^[-*]\s+\[( |x|X)\]\s+(.*)", s):
            blocks.append({"type": "to_do", "to_do": {"rich_text": _rich(m.group(2)), "checked": m.group(1) != " "}})
        elif m := re.match(r"^[-*•]\s+(.*)", s):
            blocks.append({"type": "bulleted_list_item", "bulleted_list_item": {"rich_text": _rich(m.group(1))}})
        elif m := re.match(r"^\d+[.)]\s+(.*)", s):
            blocks.append({"type": "numbered_list_item", "numbered_list_item": {"rich_text": _rich(m.group(1))}})
        elif s.startswith(">"):
            blocks.append({"type": "quote", "quote": {"rich_text": _rich(s.lstrip("> "))}})
        else:
            blocks.append({"type": "paragraph", "paragraph": {"rich_text": _rich(s)}})
        i += 1
    for b in blocks:
        b["object"] = "block"
    return blocks


def block_text(b: dict) -> str:
    data = b.get(b.get("type", ""), {})
    if b.get("type") == "child_page":
        return f"[sub-page] {data.get('title', '')}"
    if b.get("type") == "child_database":
        return f"[database] {data.get('title', '')}"
    return plain(data.get("rich_text", []))


def blocks_to_text(blocks: list[dict]) -> str:
    out = []
    prefix = {"heading_1": "# ", "heading_2": "## ", "heading_3": "### ", "bulleted_list_item": "- ",
              "numbered_list_item": "1. ", "quote": "> ", "callout": "> ", "toggle": "▸ "}
    for b in blocks:
        t = b.get("type")
        if t == "divider":
            out.append("---")
        elif t == "to_do":
            out.append(f"- [{'x' if b['to_do'].get('checked') else ' '}] {block_text(b)}")
        elif t == "code":
            out.append(f"```\n{block_text(b)}\n```")
        else:
            text = block_text(b)
            if text:
                out.append(prefix.get(t, "") + text)
    return "\n".join(out)


async def database_schema(db_id: str) -> tuple[str, dict[str, dict]]:
    db = await call(f"databases/{db_id}")
    props = db.get("properties", {})
    title_prop = next(n for n, p in props.items() if p["type"] == "title")
    return title_prop, props


def map_properties(values: dict[str, Any], schema: dict[str, dict]) -> dict:
    """Turn simple values into Notion property payloads, using the database schema."""
    out: dict[str, Any] = {}
    lower = {k.lower(): k for k in schema}
    for name, value in (values or {}).items():
        key = lower.get(name.lower())
        if key is None:
            raise NotionError(f"No property '{name}'. Available: {', '.join(schema)}")
        kind = schema[key]["type"]
        if kind in {"select", "status"}:
            out[key] = {kind: {"name": str(value)}}
        elif kind == "multi_select":
            items = value if isinstance(value, list) else [v.strip() for v in str(value).split(",")]
            out[key] = {"multi_select": [{"name": str(v)} for v in items if str(v).strip()]}
        elif kind == "rich_text":
            out[key] = {"rich_text": _rich(str(value))}
        elif kind == "date":
            out[key] = {"date": {"start": str(value)}}
        elif kind == "checkbox":
            out[key] = {"checkbox": str(value).lower() in {"true", "yes", "1", "checked"}}
        elif kind == "number":
            out[key] = {"number": float(value)}
        elif kind in {"url", "email", "phone_number"}:
            out[key] = {kind: str(value)}
        else:
            raise NotionError(f"Property '{key}' is a {kind}; set it in Notion directly.")
    return out


async def resolve_parent(ref: str) -> tuple[str, str]:
    if ref in TARGETS:
        return TARGETS[ref]
    pid = page_id(ref)
    try:
        await call(f"databases/{pid}")
        return "database", pid
    except NotionError:
        return "page", pid


async def find_existing(kind: str, parent: str, title: str) -> list[dict]:
    """Every live page under `parent` whose title matches, newest first."""
    want = norm(title)
    if not want:
        raise NotionError("A title is required")
    found: dict[str, dict] = {}
    if kind == "database":
        title_prop, _ = await database_schema(parent)
        words = sorted(want.split(), key=len, reverse=True)
        probes = {title.strip()} | ({words[0]} if words else set())
        for probe in probes:
            res = await paginate(f"databases/{parent}/query",
                                 {"filter": {"property": title_prop, "title": {"contains": probe}}}, "POST", 300)
            for p in res:
                if norm(title_of(p)) == want and not p.get("archived"):
                    found[p["id"]] = {"id": p["id"], "title": title_of(p), "url": p.get("url"),
                                      "edited": p.get("last_edited_time", "")}
    else:
        for b in await paginate(f"blocks/{parent}/children"):
            if b.get("type") == "child_page" and norm(b["child_page"]["title"]) == want:
                found[b["id"]] = {"id": b["id"], "title": b["child_page"]["title"],
                                  "url": f"https://www.notion.so/{b['id'].replace('-', '')}",
                                  "edited": b.get("last_edited_time", "")}
    return sorted(found.values(), key=lambda p: p["edited"], reverse=True)


async def append_blocks(pid: str, blocks: list[dict]) -> None:
    for i in range(0, len(blocks), 100):
        await call(f"blocks/{pid}/children", {"children": blocks[i:i + 100]}, "PATCH")


# --------------------------------------------------------------------- operations

async def search(query: str, limit: int = 10) -> list[dict]:
    res = await call("search", {"query": query, "page_size": min(limit, 50),
                                "filter": {"property": "object", "value": "page"}}, "POST")
    return [{"id": p["id"], "title": title_of(p), "url": p.get("url"),
             "parent": p.get("parent", {}).get("database_id") or p.get("parent", {}).get("page_id"),
             "edited": p.get("last_edited_time")} for p in res.get("results", [])]


async def read(ref: str) -> dict:
    pid = page_id(ref)
    page = await call(f"pages/{pid}")
    props = {}
    for name, p in page.get("properties", {}).items():
        t = p["type"]
        v = p.get(t)
        if t in {"rich_text", "title"}:
            v = plain(v)
        elif t in {"select", "status"}:
            v = (v or {}).get("name")
        elif t == "multi_select":
            v = [o["name"] for o in v or []]
        elif t == "date":
            v = (v or {}).get("start")
        elif t not in {"checkbox", "number", "url", "email", "phone_number"}:
            continue
        props[name] = v
    blocks = await paginate(f"blocks/{pid}/children", limit=400)
    return {"id": pid, "title": title_of(page), "url": page.get("url"),
            "properties": props, "content": blocks_to_text(blocks)}


async def upsert(parent_ref: str, title: str, content: str = "", mode: str = "append",
                 properties: dict | None = None) -> dict:
    mode = mode if mode in {"append", "replace"} else "append"
    async with _write_lock:
        kind, parent = await resolve_parent(parent_ref)
        props_payload: dict = {}
        if kind == "database":
            title_prop, schema = await database_schema(parent)
            props_payload = map_properties(properties or {}, schema)
        elif properties:
            raise NotionError("Properties only apply to database rows; this parent is a page.")

        matches = await find_existing(kind, parent, title)
        new_blocks = markdown_to_blocks(content) if content.strip() else []

        if not matches:
            if kind == "database":
                body_props = {title_prop: {"title": _rich(title)}, **props_payload}
                parent_obj = {"database_id": parent}
            else:
                body_props = {"title": {"title": _rich(title)}}
                parent_obj = {"page_id": parent}
            page = await call("pages", {"parent": parent_obj, "properties": body_props,
                                        "children": new_blocks[:100]}, "POST")
            if len(new_blocks) > 100:
                await append_blocks(page["id"], new_blocks[100:])
            return {"action": "created", "id": page["id"], "title": title, "url": page.get("url")}

        target = matches[0]
        result = {"id": target["id"], "title": target["title"], "url": target["url"]}
        if len(matches) > 1:
            result["warning"] = (f"{len(matches)} pages already share this title. Updated the most recent; "
                                 "Kaleb may want to merge the others: "
                                 + ", ".join(m["url"] or m["id"] for m in matches[1:]))
        changed = False
        if props_payload:
            await call(f"pages/{target['id']}", {"properties": props_payload}, "PATCH")
            changed = True

        if new_blocks:
            existing = await paginate(f"blocks/{target['id']}/children")
            body = [b for b in existing if b.get("type") not in {"child_page", "child_database"}]
            if mode == "append":
                have = {norm(block_text(b)) for b in body if norm(block_text(b))}
                fresh = [b for b in new_blocks
                         if b["type"] == "divider" or not norm(block_text(b)) or norm(block_text(b)) not in have]
                if any(b["type"] != "divider" and norm(block_text(b)) for b in fresh):
                    await append_blocks(target["id"], fresh)
                    changed = True
                    result["skipped_duplicate_blocks"] = len(new_blocks) - len(fresh)
            else:  # replace the body, keep sub-pages and databases
                if norm(blocks_to_text(body)) != norm(blocks_to_text(new_blocks)):
                    for b in body:
                        await call(f"blocks/{b['id']}", {"archived": True}, "PATCH")
                    await append_blocks(target["id"], new_blocks)
                    changed = True
        result["action"] = "updated" if changed else "unchanged"
        return result


# --------------------------------------------------------------------- SDK tools

def _ok(data: Any) -> dict:
    return {"content": [{"type": "text", "text": json.dumps(data, indent=1, ensure_ascii=False)}]}


def _err(exc: Exception) -> dict:
    return {"content": [{"type": "text", "text": f"Error: {exc}"}], "is_error": True}


TARGET_HELP = ("parent: one of " + ", ".join(TARGETS) +
               ", or a Notion page/database id or URL")


@tool("notion_search", "Search Notion pages the integration can see. Returns id, title, url, parent.",
      {"type": "object", "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}},
       "required": ["query"]})
async def t_search(args: dict) -> dict:
    try:
        return _ok(await search(args["query"], int(args.get("limit") or 10)))
    except Exception as exc:  # noqa: BLE001
        return _err(exc)


@tool("notion_read", "Read a Notion page: properties and content as markdown-ish text.",
      {"type": "object", "properties": {"page": {"type": "string", "description": "page id or URL"}},
       "required": ["page"]})
async def t_read(args: dict) -> dict:
    try:
        return _ok(await read(args["page"]))
    except Exception as exc:  # noqa: BLE001
        return _err(exc)


@tool("notion_upsert",
      "The ONLY way to write to Notion. Creates a page, or updates the existing page with the same "
      "title under the same parent (never duplicates). mode 'append' adds content and skips paragraphs "
      "already on the page; 'replace' rewrites the page body (sub-pages kept). properties sets database "
      "columns by name, e.g. {\"Tags\": [\"Resources\"], \"Status\": \"In progress\"}. " + TARGET_HELP,
      {"type": "object", "properties": {
          "parent": {"type": "string"},
          "title": {"type": "string"},
          "content": {"type": "string", "description": "markdown: #, -, 1., - [ ], >, ```, ---"},
          "mode": {"type": "string", "enum": ["append", "replace"]},
          "properties": {"type": "object"}},
       "required": ["parent", "title"]})
async def t_upsert(args: dict) -> dict:
    try:
        return _ok(await upsert(args["parent"], args["title"], args.get("content") or "",
                                args.get("mode") or "append", args.get("properties")))
    except Exception as exc:  # noqa: BLE001
        return _err(exc)


SERVER = create_sdk_mcp_server("notion", tools=[t_search, t_read, t_upsert])
TOOL_NAMES = ["mcp__notion__notion_search", "mcp__notion__notion_read", "mcp__notion__notion_upsert"]
