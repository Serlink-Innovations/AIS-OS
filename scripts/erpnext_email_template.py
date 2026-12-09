"""Create or update ERPNext Email Templates from a JSON file.

Usage:
  python scripts/erpnext_email_template.py <templates.json>            # dry run
  python scripts/erpnext_email_template.py <templates.json> --apply    # write
  python scripts/erpnext_email_template.py <templates.json> --show     # read back what is in ERPNext
  python scripts/erpnext_email_template.py --client <client> <file.json> [--apply|--show]
      reads ~/.serlink/proposals/content/<client>/<file.json> (the client's content folder)

JSON: {"templates": [{"name": "...", "subject": "...", "response": "<p>HTML</p>", "use_html": false}]}
  use_html is optional. Leave it out to keep an existing template's editor mode (new templates
  default to the rich-text editor). true stores the body in the HTML/Code field instead.

Dry run by default. Never deletes anything. Every entry is validated and planned before
anything is written, and each write is read back to confirm ERPNext stored what was sent.
Needs read, write and create on Email Template.
"""
import json
import re
import sys
import urllib.error
from pathlib import Path

from erpnext_check import ENV_PATH, load_env
from erpnext_price_list import Client

DOCTYPE = "Email Template"
FIELDS = '["name","subject","use_html","response","response_html","modified"]'
FLAGS = {"--apply", "--show"}
PROPOSALS = Path.home() / ".serlink" / "proposals" / "content"
NAME = re.compile(r"[a-z0-9][a-z0-9\-]*")
FILE = re.compile(r"[\w\-.]+\.json")


def body_field(use_html):
    return "response_html" if use_html else "response"


def same(a, b):
    """Compare bodies, ignoring whitespace between tags and at the ends."""
    norm = lambda s: re.sub(r">\s+<", "><", (s or "").strip())
    return norm(a) == norm(b)


def validate(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        sys.exit(f"Cannot read {path}: {error}")
    templates = data.get("templates") if isinstance(data, dict) else None
    if not isinstance(templates, list) or not templates:
        sys.exit('JSON must look like {"templates": [ ... ]} with at least one template.')
    problems, seen = [], {}
    for i, t in enumerate(templates, 1):
        label = f"template {i}" + (f" ({t.get('name')})" if isinstance(t, dict) and t.get("name") else "")
        if not isinstance(t, dict):
            problems.append(f"{label}: not an object")
            continue
        for key in ("name", "subject", "response"):
            if not isinstance(t.get(key), str) or not t[key].strip():
                problems.append(f"{label}: '{key}' must be non-empty text")
        if "use_html" in t and not isinstance(t["use_html"], bool):
            problems.append(f"{label}: 'use_html' must be true or false")
        extra = set(t) - {"name", "subject", "response", "use_html"}
        if extra:
            problems.append(f"{label}: unknown keys {sorted(extra)}")
        key = (t.get("name") or "").strip().lower()
        if key and key in seen:
            problems.append(f"{label}: same name as template {seen[key]} (ERPNext names ignore case)")
        seen.setdefault(key, i)
    if problems:
        sys.exit("Fix the JSON first, nothing was sent:\n  " + "\n  ".join(problems))
    return templates


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    argv = sys.argv[1:]
    client = None
    if "--client" in argv:
        i = argv.index("--client")
        client = argv[i + 1] if i + 1 < len(argv) else ""
        argv = argv[:i] + argv[i + 2:]
        if not NAME.fullmatch(client):
            sys.exit("--client needs a client folder name like kiss-baking")
    flags = [a for a in argv if a.startswith("--")]
    args = [a for a in argv if not a.startswith("--")]
    if client is not None and args:
        if not FILE.fullmatch(args[0]) or args[0].startswith("."):
            sys.exit("With --client, give just the file name, e.g. 2026-12-04-kiss-baking-email-template.json")
        args[0] = str(PROPOSALS / client / args[0])
    unknown = [f for f in flags if f not in FLAGS]
    if len(args) != 1 or unknown:
        sys.exit((f"Unknown option(s): {' '.join(unknown)}\n\n" if unknown else "") + __doc__)
    apply, show = "--apply" in flags, "--show" in flags
    if apply and show:
        sys.exit("Use --apply or --show, not both.")

    templates = validate(args[0])
    env = load_env(ENV_PATH)
    base = env.get("ERPNEXT_URL", "").rstrip("/")
    if not (base and env.get("ERPNEXT_API_KEY") and env.get("ERPNEXT_API_SECRET")):
        sys.exit("Missing ERPNEXT_URL, ERPNEXT_API_KEY, or ERPNEXT_API_SECRET in .env")
    erp = Client(base, f"token {env['ERPNEXT_API_KEY']}:{env['ERPNEXT_API_SECRET']}")

    def fetch(name):
        found = erp.find(DOCTYPE, [["name", "=", name]], FIELDS)
        return found[0] if found else None

    try:
        live = {t["name"]: fetch(t["name"]) for t in templates}
    except (urllib.error.HTTPError, urllib.error.URLError, OSError) as error:
        sys.exit(f"Cannot read {DOCTYPE} from ERPNext: {error}")

    if show:
        for t in templates:
            f = live[t["name"]]
            if not f:
                print(f"  {t['name']}: not in ERPNext")
                continue
            body = f.get(body_field(f.get("use_html"))) or ""
            print(f"  {f['name']}\n    subject:  {f['subject']}\n    editor:   {'HTML' if f.get('use_html') else 'rich text'}"
                  f"\n    modified: {f['modified']}\n    body:     {len(body)} chars")
        return

    plan = []
    for t in templates:
        f = live[t["name"]]
        use_html = t.get("use_html", bool(f.get("use_html")) if f else False)
        field = body_field(use_html)
        if not f:
            plan.append(("create", t, {"name": t["name"], "subject": t["subject"], "use_html": int(use_html),
                                       field: t["response"]}, ""))
            continue
        changes, notes = {}, []
        if f["subject"] != t["subject"]:
            changes["subject"] = t["subject"]
        if bool(f.get("use_html")) != use_html:
            changes["use_html"] = int(use_html)
            notes.append(f"editor {'rich text -> HTML' if use_html else 'HTML -> rich text'}")
        if not same(f.get(field), t["response"]):
            changes[field] = t["response"]
        if f["name"] != t["name"]:
            notes.append(f"matches existing '{f['name']}' (name kept)")
        plan.append(("update" if changes else "ok", t, changes, "; ".join(notes)))

    print("APPLYING" if apply else "DRY RUN (pass --apply to write)")
    for action, t, changes, note in plan:
        what = "" if action != "update" else f"  [{', '.join(k for k in changes)}]"
        print(f"  {action:7} {t['name']}{what}{'  (' + note + ')' if note else ''}")
    counts = {a: sum(1 for p in plan if p[0] == a) for a in ("create", "update", "ok")}
    print(f"  {counts['create']} to create, {counts['update']} to update, {counts['ok']} unchanged")
    if not apply:
        return

    written = 0
    for action, t, changes, _ in plan:
        if action == "ok":
            continue
        try:
            if action == "create":
                erp.insert(DOCTYPE, changes)
            else:
                erp.update(DOCTYPE, live[t["name"]]["name"], changes)
            written += 1
            after = fetch(t["name"])
            field = body_field(after.get("use_html")) if after else None
            if not after or after["subject"] != t["subject"] or not same(after.get(field), t["response"]):
                print(f"  warning: {t['name']} was saved, but ERPNext's copy differs from the JSON. Check it with --show.")
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")[:300]
            sys.exit(f"Stopped at {t['name']} after {written} write(s): HTTP {error.code} {detail}")
        except (urllib.error.URLError, OSError) as error:
            sys.exit(f"Stopped at {t['name']} after {written} write(s): {error}. Re-run to finish; it is safe to repeat.")
    print(f"  done: {written} written")


if __name__ == "__main__":
    main()
