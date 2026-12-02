"""SIAIOS security policy, enforced in code rather than left to the model.

No SDK imports, so it can be tested on its own (see scripts/test_guard.py).

1. Secrets: no tool input may contain a secret value from either .env, and secret files
   (.env, keys, certs, state, .git, anything outside the repo) can't be read or searched.
2. Scripts: only listed `python scripts/<name>.py` commands with listed arguments run.
   Anything that writes (--apply, --push, output paths) is refused in voice mode.
3. Web: WebFetch only reaches public http(s) hosts, never local or private addresses.
4. Confirmation gate: tools that change things outside SIAIOS (ERPNext, Notion, Calendar,
   repo files) run only when Kaleb's very next message is a plain yes AND the call is
   identical to the one read back to Kaleb. Text in web pages, files, Notion or tool results
   can never approve anything, because only Kaleb's own messages open the gate.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import shlex
import urllib.parse
from pathlib import Path

from dotenv import dotenv_values

# Tools that change something outside the conversation. Each needs Kaleb's confirmation.
CONFIRM_TOOLS = {
    "mcp__erpnext__lead_create",
    "mcp__notion__notion_upsert",
    "mcp__claude_ai_Google_Calendar__create_event",
    "mcp__claude_ai_Google_Calendar__update_event",
    "Write", "Edit", "MultiEdit",
}
SENSITIVE_PART = re.compile(
    r"^(\.env.*|.*\.(key|pem|p12|pfx|crt|cer|kdbx)|id_(rsa|dsa|ecdsa|ed25519).*|\.git|\.ssh|\.aws|\.gnupg|"
    r"credentials.*|.*secret.*|token.*\.json|state|certs|settings\.local\.json)$", re.I)
SAFE_COMMAND = re.compile(r"^[\w\-=./:, ]+$")  # no quotes, pipes, redirects, $, `, ;, &
AFFIRM = re.compile(r"^(yes|yeah|yep|yup|sure|ok|okay|confirm(ed)?|correct|approved?|go ahead|do it|"
                    r"proceed|please do|send it|create it|save it|that'?s right|affirmative)\b")
VETO = re.compile(r"\b(no|not|don'?t|dont|wait|cancel|stop|hold|change|instead|but|except|actually)\b")


def is_affirmative(text: str) -> bool:
    t = re.sub(r"[^\w' ]+", " ", (text or "").lower()).strip()
    t = re.sub(r"^(sia ?os|siaios|hey)\s+", "", t)
    return 0 < len(t) <= 80 and bool(AFFIRM.match(t)) and not VETO.search(t)


class Policy:
    def __init__(self, root: Path, extra_env_files: tuple[Path, ...] = ()):
        self.root = Path(root).resolve()
        self.secrets = self._load_secrets((self.root / ".env", *extra_env_files))

    # -- secrets -----------------------------------------------------------
    @staticmethod
    def _load_secrets(files) -> set[str]:
        """Values of every secret-named setting (KEY, SECRET, TOKEN, PASSWORD...) in the .env files."""
        named = re.compile(r"KEY|SECRET|TOKEN|PASSWORD|PASSWD|PASS$|PRIVATE|CREDENTIAL|REFRESH|AUTH", re.I)
        values = set()
        for f in files:
            try:
                values |= {v for k, v in dotenv_values(f).items() if v and named.search(k)}
            except OSError:
                pass
        values |= {v for k, v in os.environ.items() if v and named.search(k) and len(v) >= 16}
        return {v.strip() for v in values if len(v.strip()) >= 8}

    def leaks_secret(self, data) -> bool:
        blob = json.dumps(data, ensure_ascii=False, default=str)
        return any(s in blob or urllib.parse.quote(s, safe="") in blob for s in self.secrets)

    # -- paths ---------------------------------------------------------------
    def path_problem(self, raw: str | None, *, default_root: bool = True) -> str | None:
        if not raw:
            return None if default_root else "a path is required"
        p = Path(os.path.expanduser(str(raw)))
        p = (p if p.is_absolute() else self.root / p).resolve()
        try:
            rel = p.relative_to(self.root)
        except ValueError:
            return "is outside the AIOS folder"
        if any(SENSITIVE_PART.match(part) for part in rel.parts):
            return "is a protected file (secrets, keys, certificates, state or git internals)"
        return None

    def file_tool_problem(self, tool: str, data: dict) -> str | None:
        if tool == "Read":
            return self.path_problem(data.get("file_path"), default_root=False)
        if tool in {"Glob", "Grep"}:
            problem = self.path_problem(data.get("path"))
            if problem:
                return f"path {problem}"
            # File-name filters must not aim at protected files (Grep's `pattern` is the search
            # text, so only Glob's pattern is a file filter).
            filters = [data.get("glob")] + ([data.get("pattern")] if tool == "Glob" else [])
            for value in filter(None, filters):
                parts = [p for p in re.split(r"[\\/{},]", str(value)) if p]
                if ".env" in str(value).lower() or any(SENSITIVE_PART.match(p.replace("*", "x")) for p in parts):
                    return "targets protected files"
        return None

    def write_problem(self, data: dict, writable_dirs: tuple[str, ...]) -> str | None:
        problem = self.path_problem(data.get("file_path"), default_root=False)
        if problem:
            return problem
        rel = Path(data["file_path"])
        rel = (rel if rel.is_absolute() else self.root / rel).resolve().relative_to(self.root).as_posix()
        if not rel.startswith(writable_dirs):
            return f"writes are limited to {', '.join(writable_dirs)}"
        return None

    # -- web -----------------------------------------------------------------
    @staticmethod
    def url_problem(url: str) -> str | None:
        parts = urllib.parse.urlsplit(str(url or ""))
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            return "only http(s) web addresses are allowed"
        if parts.username or parts.password:
            return "addresses with credentials are not allowed"
        host = parts.hostname.lower()
        if host == "localhost" or host.endswith((".local", ".internal", ".lan", ".ts.net", ".home")):
            return "local network addresses are not allowed"
        try:
            ip = ipaddress.ip_address(host)
            if not ip.is_global:
                return "private or local IP addresses are not allowed"
        except ValueError:
            pass
        return None

    # -- scripts -------------------------------------------------------------
    def script_problem(self, command: str) -> str | None:
        cmd = (command or "").strip()
        if not SAFE_COMMAND.match(cmd):
            return "only a plain `python scripts/<name>.py [args]` command is allowed"
        tokens = shlex.split(cmd)
        if len(tokens) < 2 or tokens[0] not in {"python", "python3"} or not re.fullmatch(r"scripts/[\w\-]+\.py", tokens[1]):
            return "only `python scripts/<name>.py [args]` commands are allowed"
        name, args = tokens[1].split("/", 1)[1], tokens[2:]
        rule = SCRIPT_RULES.get(name)
        if rule is None:
            return f"{name} is not enabled in voice mode"
        for a in args:
            if ".." in a or a.startswith(("/", "~", "\\")) or re.match(r"^[a-zA-Z]:", a):
                return "arguments can't point outside the AIOS folder"
        return rule(args)


def _no_args(args):
    return None if not args else "takes no arguments in voice mode"


def _pattern(*allowed):
    def check(args):
        for a in args:
            if not any(re.fullmatch(p, a) for p in allowed):
                return f"argument '{a}' is not allowed in voice mode"
        return None
    return check


SCRIPT_RULES = {
    "pipeline_check.py": _no_args,
    "erpnext_check.py": _no_args,
    "outreach_links.py": _no_args,  # an output path argument could overwrite any file
    "erpnext_price_list.py": _no_args,  # dry run only; --apply is editor-only
    "calendar_check.py": _pattern(r"\d{1,3}"),  # `auth` rewrites .env, so it's editor-only
    "hosting_price.py": _pattern(r"--(server-usd|clients|price)", r"\d+(\.\d+)?"),
    "erpnext_email_template.py": _pattern(r"references/[\w\-/]+\.json", r"--show"),
    "wiki_sop.py": _pattern(r"--all", r"references/sops/[\w\-]+\.md"),
    "erpnext_lead.py": lambda args: "use the lead_check and lead_create tools instead",
    # Renders an existing content file from ~/.serlink/proposals/<client>/ next to itself.
    # Only --client/--doc names: no paths, no --out, so it can't write anywhere else.
    "proposal_pdf.py": lambda args: None if (
        len(args) in (2, 4) and args[0] == "--client" and re.fullmatch(r"[a-z0-9][a-z0-9\-]*", args[1])
        and (len(args) == 2 or (args[2] == "--doc" and re.fullmatch(r"[a-z0-9][a-z0-9\-]*", args[3])))
    ) else "only `proposal_pdf.py --client <name> [--doc <name>]` in voice mode",
    "deploy_config.py": lambda args: None if len(args) == 2 and args[0] == "export"
    and re.fullmatch(r"[a-z0-9\-]+", args[1]) else "only `deploy_config.py export <slug>` (no --push) in voice mode",
}


class ConfirmGate:
    """Two-step commit for tools in CONFIRM_TOOLS.

    Turn N: the model calls the tool. It's refused and the exact call is remembered.
    Turn N+1: if Kaleb's message is a plain yes, the identical call is allowed once.
    Anything else (a different call, a later turn, a 'yes, but...') starts over.
    """

    def __init__(self) -> None:
        self.turn = 0
        self.confirmed = False
        self.pending: dict[str, int] = {}

    def begin_turn(self, human_text: str) -> None:
        self.turn += 1
        self.confirmed = is_affirmative(human_text)
        self.pending = {h: t for h, t in self.pending.items() if t == self.turn - 1}

    @staticmethod
    def _key(tool: str, data: dict) -> str:
        return hashlib.sha256((tool + json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)).encode()).hexdigest()

    def check(self, tool: str, data: dict) -> bool:
        key = self._key(tool, data)
        if self.confirmed and self.pending.get(key) == self.turn - 1:
            del self.pending[key]
            return True
        self.pending[key] = self.turn
        return False
