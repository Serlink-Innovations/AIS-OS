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
    def __init__(self, root: Path, extra_env_files: tuple[Path, ...] = (), content_root: Path | None = None,
                 read_roots: tuple[Path, ...] = ()):
        self.root = Path(root).resolve()
        # Client content files (proposal/quotation JSON) live outside the public repo.
        self.content_root = Path(content_root).resolve() if content_root else None
        # Extra read-only folders outside the repo (documents clients send in).
        self.read_roots = tuple(Path(r).resolve() for r in read_roots)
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
        p = self._resolve(raw)
        if self._content_rel(p) is not None or any(p.is_relative_to(r) for r in self.read_roots):
            return None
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

    def _resolve(self, raw) -> Path:
        p = Path(os.path.expanduser(str(raw)))
        return (p if p.is_absolute() else self.root / p).resolve()

    def _content_rel(self, p: Path) -> tuple[str, ...] | None:
        if not self.content_root:
            return None
        try:
            return p.relative_to(self.content_root).parts
        except ValueError:
            return None

    def write_problem(self, data: dict, writable_dirs: tuple[str, ...]) -> str | None:
        problem = self.path_problem(data.get("file_path"), default_root=False)
        if problem:
            return problem
        target = self._resolve(data["file_path"])
        parts = self._content_rel(target)
        if any(target.is_relative_to(r) for r in self.read_roots):
            return "received and uploaded documents are read-only"
        if parts is not None:
            if len(parts) == 2 and re.fullmatch(SLUG, parts[0]) and re.fullmatch(r"[\w\-.]+\.json", parts[1]):
                return None
            return "client content files must be <content folder>/<client>/<name>.json"
        rel = target.relative_to(self.root).as_posix()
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


SLUG = r"[a-z0-9][a-z0-9\-]*"
# Scripts that change files: allowed by SCRIPT_RULES, then held for Kaleb's yes like Write.
CONFIRM_SCRIPTS = {"proposal_file.py"}
# Scripts held for Kaleb's yes only when they write (the flag is present); dry runs go straight through.
CONFIRM_FLAGS = {"erpnext_email_template.py": "--apply", "erpnext_quotation.py": "--apply"}


def needs_confirmation(command: str) -> bool:
    name = script_name(command)
    if name in CONFIRM_SCRIPTS:
        return True
    flag = CONFIRM_FLAGS.get(name or "")
    return bool(flag) and flag in shlex.split(command or "")


def script_name(command: str) -> str | None:
    m = re.match(r"^python3?\s+scripts/([\w\-]+\.py)\b", (command or "").strip())
    return m.group(1) if m else None


SCRIPT_RULES = {
    "pipeline_check.py": _no_args,
    "erpnext_check.py": _no_args,
    "outreach_links.py": _no_args,  # an output path argument could overwrite any file
    "erpnext_price_list.py": _no_args,  # dry run only; --apply is editor-only
    "calendar_check.py": _pattern(r"\d{1,3}"),  # `auth` rewrites .env, so it's editor-only
    "hosting_price.py": _pattern(r"--(server-usd|clients|price)", r"\d+(\.\d+)?"),
    # Email templates from references/ or a client's proposals/content folder. --apply writes to
    # ERPNext (Email Template only: the API user has no other write access) and needs Kaleb's yes.
    # `--client <name> <file>.json` reads that client's proposals/content folder (the script builds
    # the path, so no path argument is needed).
    "erpnext_email_template.py": lambda args: None if (
        (len(args) in (1, 2) and re.fullmatch(r"references/[\w\-/]+\.json", args[0])
         and args[1:] in ([], ["--apply"], ["--show"]))
        or (len(args) in (3, 4) and args[0] == "--client" and re.fullmatch(SLUG, args[1])
            and re.fullmatch(r"[\w\-]+\.json", args[2]) and args[3:] in ([], ["--apply"], ["--show"]))
    ) else "only `erpnext_email_template.py references/<file>.json [--apply|--show]` or "
           "`--client <name> <file>.json [--apply|--show]` in voice mode",
    # Draft quotations from a client's proposals/content JSON. --apply creates a DRAFT Quotation in
    # ERPNext (never submits or deletes) and needs Kaleb's yes. Client folder names may be upper case.
    "erpnext_quotation.py": lambda args: None if (
        len(args) in (3, 4) and args[0] == "--client" and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\-]*", args[1])
        and re.fullmatch(r"[\w\-]+\.json", args[2]) and args[3:] in ([], ["--apply"])
    ) else "only `erpnext_quotation.py --client <name> <file>.json [--apply]` in voice mode",
    "wiki_sop.py": _pattern(r"--all", r"references/sops/[\w\-]+\.md"),
    "erpnext_lead.py": lambda args: "use the lead_check and lead_create tools instead",
    # Renders proposals/content/<client>/<doc>.json to proposals/documents/<client>/<doc>.pdf.
    # Only --client/--doc names: no paths, no --out, so it can't write anywhere else.
    "proposal_pdf.py": lambda args: None if (
        len(args) in (2, 4) and args[0] == "--client" and re.fullmatch(r"[a-z0-9][a-z0-9\-]*", args[1])
        and (len(args) == 2 or (args[2] == "--doc" and re.fullmatch(r"[a-z0-9][a-z0-9\-]*", args[3])))
    ) else "only `proposal_pdf.py --client <name> [--doc <name>]` in voice mode",
    # Moves brainstorms/<file> into proposals/content|received/<client>/. Never overwrites.
    "proposal_file.py": lambda args: None if (
        len(args) == 3 and re.fullmatch(r"brainstorms/[\w\-.]+\.(json|pdf|docx|xlsx|csv|png|jpg|jpeg)", args[0], re.I)
        and args[1] == "--client" and re.fullmatch(SLUG, args[2])
    ) else "only `proposal_file.py brainstorms/<file> --client <name>` in voice mode",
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
