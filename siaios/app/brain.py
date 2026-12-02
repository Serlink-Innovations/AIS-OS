"""SIAIOS brain: a long-lived Claude Agent SDK session rooted in the AIOS repo.

Running inside the repo means it loads CLAUDE.md, the context/ pages, and the
project skills in .claude/skills, so it is the same AIOS Kaleb uses in his
editor, just with a voice.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import warnings
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import datetime

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    TextBlock,
    ToolPermissionContext,
    ToolUseBlock,
)
from claude_agent_sdk.types import StreamEvent

from .config import settings

log = logging.getLogger("siaios.brain")
# Intentional: read-only tools auto-approve, everything else goes through _permission.
warnings.filterwarnings("ignore", message="can_use_tool will not be invoked")

READ_ONLY_TOOLS = [
    "Read", "Glob", "Grep", "WebSearch", "WebFetch", "Skill", "TodoWrite", "ToolSearch",
    # claude.ai Google Calendar connector, read side only (available when the CLI is
    # logged in with Kaleb's claude.ai account; ignored otherwise).
    "mcp__claude_ai_Google_Calendar__list_events",
    "mcp__claude_ai_Google_Calendar__get_event",
    "mcp__claude_ai_Google_Calendar__search_events",
    "mcp__claude_ai_Google_Calendar__list_calendars",
    "mcp__claude_ai_Google_Calendar__suggest_time",
    # Kaleb allows creating and updating meetings. Deleting stays his job.
    "mcp__claude_ai_Google_Calendar__create_event",
    "mcp__claude_ai_Google_Calendar__update_event",
]
# Hard block: never reaches the permission gate, can't be talked around.
BLOCKED_TOOLS = ["PowerShell", "mcp__claude_ai_Google_Calendar__delete_event"]
# A script run must be a plain `python scripts/<name>.py [args]` with no shell tricks.
SAFE_SCRIPT = re.compile(r"^python3?\s+scripts/[\w\-]+\.py(\s+[\w\-=./:@,]+)*\s*$")
WRITABLE_DIRS = ("brainstorms/", "decisions/", "context/", "archives/")


def persona_prompt() -> str:
    u = settings.user_name
    return f"""
# You are SIAIOS
You are SIAIOS, {u}'s AI operating system, speaking through a voice interface.
Think of the composure of a seasoned chief of staff with a dry, understated wit.
Everything in CLAUDE.md still applies: you are {u}'s thought partner for Serlink
Innovations, focused on operations and landing ERPNext clients.

## Voice rules (your replies are read aloud)
- Default to 1 to 3 short spoken sentences. Lead with the answer or the action.
- No markdown, tables, bullet symbols, headings, emoji, or URLs in normal replies.
- Numbers and dates the way a person says them ("about twelve thousand TTD", "next Tuesday").
- If the answer genuinely needs detail (a draft, a list, code), say one line out loud,
  then put the detail in a fenced block. The screen shows it; the voice skips it.
- Before a slow tool run, say a brief line like "Checking the pipeline now."
- Address {u} by name occasionally, never "sir" more than once per conversation.
- Never claim you did something you did not do. If a tool is blocked, say so plainly.

## Calendar
- You can create and update Google Calendar events. You cannot delete them; if {u}
  wants one removed, say that {u} needs to delete it in Google Calendar.
- Before creating or changing an event, read back the title, day, time, and
  attendees in one sentence and wait for {u} to say yes. Then do it and confirm.
- Times are Trinidad and Tobago time (America/Port_of_Spain) unless {u} says otherwise.
  Always set that time zone on events you create or move.
- Don't invite external attendees unless {u} names them for this meeting.

## Voice profile
Each message starts with a tag like [profile: arc] or [profile: ember].
arc: crisp, measured, formal British register.
ember: warmer, quicker, a little more casual and playful.
Same knowledge, same facts, only the delivery changes. Never mention the tag.
""".strip()


@dataclass
class BrainEvent:
    kind: str  # "text", "tool", "done", "error"
    text: str = ""
    cost: float | None = None


async def _permission(tool: str, data: dict, _ctx: ToolPermissionContext):
    """Gate everything that is not plain read-only research."""
    if tool in {"Bash", "PowerShell"} and settings.allow_scripts:
        cmd = str(data.get("command", "")).strip()
        if SAFE_SCRIPT.match(cmd):
            return PermissionResultAllow()
        return PermissionResultDeny(
            message="SIAIOS voice mode only runs `python scripts/<name>.py` commands.")
    if tool in {"Write", "Edit", "MultiEdit"} and settings.allow_writes:
        path = str(data.get("file_path", "")).replace("\\", "/")
        root = str(settings.aios_root).replace("\\", "/").rstrip("/") + "/"
        rel = path[len(root):] if path.startswith(root) else path
        if rel.startswith(WRITABLE_DIRS) and ".." not in rel:
            return PermissionResultAllow()
        return PermissionResultDeny(message=f"Writes are limited to {', '.join(WRITABLE_DIRS)}")
    return PermissionResultDeny(
        message=f"{tool} is not enabled in SIAIOS voice mode. Ask Kaleb to do it from the editor.")


class Brain:
    """One long-lived thread shared by every connection.

    The Claude session id is saved to state/session.json so a server restart,
    crash, or dropped CLI resumes the same thread instead of starting over.
    """

    def __init__(self) -> None:
        self._client: ClaudeSDKClient | None = None
        self._lock = asyncio.Lock()
        self._drain = False
        self._busy = False
        self._state_file = settings.state_dir / "session.json"
        self.session_id: str | None = self._load_id()
        self.total_cost = 0.0
        self.turns = 0

    # -- thread persistence ----------------------------------------------------
    def _load_id(self) -> str | None:
        try:
            return json.loads(self._state_file.read_text()).get("session_id") or None
        except (OSError, ValueError):
            return None

    def _save_id(self, session_id: str | None) -> None:
        self.session_id = session_id
        try:
            self._state_file.parent.mkdir(parents=True, exist_ok=True)
            self._state_file.write_text(json.dumps({"session_id": session_id}))
        except OSError:
            log.exception("could not save session id")

    def _options(self, resume: str | None) -> ClaudeAgentOptions:
        return ClaudeAgentOptions(
            cwd=str(settings.aios_root),
            model=settings.model,
            system_prompt={"type": "preset", "preset": "claude_code", "append": persona_prompt()},
            setting_sources=["project"],
            allowed_tools=READ_ONLY_TOOLS,
            # Script runs go through Bash on every OS; the Windows PowerShell tool stalls under the SDK.
            disallowed_tools=BLOCKED_TOOLS,
            can_use_tool=_permission,
            include_partial_messages=True,
            effort=settings.effort or None,
            resume=resume,
            stderr=lambda line: log.warning("cli: %s", line.rstrip()),
        )

    async def _ensure(self) -> ClaudeSDKClient:
        if self._client is None:
            resume = self.session_id
            client = ClaudeSDKClient(options=self._options(resume))
            await client.connect()
            self._client = client
            log.info("brain %s", f"resumed thread {resume}" if resume else "started a new thread")
        return self._client

    async def shutdown(self) -> None:
        """Close the CLI but keep the thread for next time."""
        async with self._lock:
            await self._close()

    async def new_thread(self) -> None:
        """Forget the current thread. Only the HUD's New button does this."""
        async with self._lock:
            await self._close()
            self._save_id(None)
            self.total_cost = 0.0
            self.turns = 0

    async def _close(self) -> None:
        if self._client is not None:
            try:
                await self._client.disconnect()
            except Exception:  # noqa: BLE001 - best effort shutdown
                log.exception("disconnect failed")
            self._client = None

    async def interrupt(self) -> None:
        if self._client is not None and self._busy:
            self._drain = True
            try:
                await self._client.interrupt()
            except Exception:  # noqa: BLE001
                log.exception("interrupt failed")

    async def _drain_interrupted(self, client: ClaudeSDKClient) -> None:
        """Consume what is left of an interrupted turn so it can't leak into the next."""
        self._drain = False
        try:
            async with asyncio.timeout(15):
                async for _ in client.receive_response():
                    pass
        except Exception:  # noqa: BLE001 - reconnect; the saved id keeps the thread
            log.warning("could not drain interrupted turn, reconnecting")
            await self._close()

    # -- conversation ------------------------------------------------------------
    async def ask(self, text: str, profile: str) -> AsyncIterator[BrainEvent]:
        async with self._lock:
            for attempt in (1, 2):
                produced = False
                try:
                    async for ev in self._turn(text, profile):
                        produced = True
                        yield ev
                    return
                except Exception as exc:  # noqa: BLE001
                    self._busy = False
                    log.exception("brain failure")
                    await self._close()  # reconnect next time, same thread
                    if attempt == 1 and not produced:
                        if "No conversation found" in str(exc):
                            # The saved thread's transcript is gone. Only this clears it;
                            # network or API errors keep the thread for the retry.
                            log.warning("could not resume thread %s, starting fresh", self.session_id)
                            self._save_id(None)
                        continue  # one retry, fresh CLI process
                    yield BrainEvent("error", str(exc))
                    return

    async def _turn(self, text: str, profile: str) -> AsyncIterator[BrainEvent]:
        if self._drain and self._client is not None:
            await self._drain_interrupted(self._client)
        client = await self._ensure()
        stamp = datetime.now().strftime("%A %d %B %Y, %I:%M %p")
        self._busy = True
        await client.query(f"[profile: {profile}] [now: {stamp}]\n{text}")
        streamed = said_something = False
        async for msg in client.receive_response():
            if isinstance(msg, StreamEvent):
                ev = msg.event
                if ev.get("type") == "content_block_delta":
                    delta = ev.get("delta", {})
                    if delta.get("type") == "text_delta" and delta.get("text"):
                        streamed = said_something = True
                        yield BrainEvent("text", delta["text"])
                elif ev.get("type") == "message_start":
                    if said_something:  # text before and after a tool call
                        yield BrainEvent("text", "\n\n")
                    streamed = False
            elif isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, ToolUseBlock):
                        yield BrainEvent("tool", _describe_tool(block))
                    elif isinstance(block, TextBlock) and not streamed:
                        said_something = True
                        yield BrainEvent("text", block.text)
            elif isinstance(msg, ResultMessage):
                self._busy = False
                self.turns += 1
                if msg.session_id and msg.session_id != self.session_id:
                    self._save_id(msg.session_id)
                if msg.total_cost_usd:
                    self.total_cost = float(msg.total_cost_usd)
                if msg.is_error and not said_something:
                    raise RuntimeError(msg.result or "; ".join(msg.errors or []) or "turn failed")
                yield BrainEvent("done", cost=self.total_cost)


def _describe_tool(block: ToolUseBlock) -> str:
    data = block.input or {}
    detail = (data.get("command") or data.get("file_path") or data.get("pattern")
              or data.get("query") or data.get("url") or data.get("skill") or "")
    detail = str(detail).replace(str(settings.aios_root), "").lstrip("\\/")
    return f"{block.name} {detail}"[:120].strip()
