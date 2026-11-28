"""Publish version-controlled SOPs from references/sops/ to the ERPNext Wiki.

The Markdown sources in git are the master copies. The Wiki holds the published copies,
in a dedicated space (default "Standard Operating Procedures") arranged as
<wiki_group> > "<ID>: <Title>", plus an "SOP Register" page at the top. In a shared space
(for example "Wiki") everything sits under an "SOPs" group instead.
Publishing goes through one Wiki Change Request, so the Wiki keeps its own review and
revision history. The script opens and submits it; Kaleb approves and merges it.

Checks on every run:
- Front matter has every required field, and the ID looks like SOP-<DEPT>-<NNN>.
- Sections are numbered 1..N in order: 1 is PURPOSE, 2 is SCOPE, the last is DOCUMENT CONTROL.
- The header version matches the last Revision History row, in ascending order.
- The live Wiki copy is compared: new, needs update, or current. Same version with different
  content is refused (bump the version, or pull a Wiki edit back into git).

With --apply it also refuses uncommitted sources or an already-open Change Request with the same
title, then opens one Change Request with every SOP that changed (and the register), submits it
for review, and stops. It never approves, merges or deletes.

--retire-from <space> opens a Change Request that deletes the "SOPs" group (and every page under it)
from that space. It refuses unless every SOP is live and current in the target space first.

Usage:
  python scripts/wiki_sop.py --all [--space "<name>"] [--apply]
  python scripts/wiki_sop.py references/sops/SOP-IT-001-server-migration.md [...] [--apply]
  python scripts/wiki_sop.py --all --retire-from Wiki [--apply]
"""
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from erpnext_check import ENV_PATH, load_env

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "references" / "sops"
OUT_DIR = SRC_DIR / "wiki"
DEFAULT_SPACE = "Standard Operating Procedures"
SOP_GROUP = "SOPs"
REGISTER_TITLE = "SOP Register"
CR_API = "/api/method/wiki.frappe_wiki.doctype.wiki_change_request.wiki_change_request."
OPEN_STATUSES = {"Draft", "In Review", "Changes Requested", "Approved"}
REQUIRED = ["id", "title", "version", "effective_date", "status", "document_owner", "process_owner",
            "system_of_record", "classification", "review_frequency", "wiki_group"]


# ---------- SOP sources ----------

def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def version_tuple(v):
    return tuple(int(p) for p in v.split("."))


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def load(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        sys.exit(f"{path.name}: no front matter block.")
    meta = dict(line.split(": ", 1) for line in match.group(1).splitlines() if ": " in line)
    body = match.group(2).strip()
    meta["_path"] = path.relative_to(ROOT).as_posix()
    problems = [f"missing {k}" for k in REQUIRED if not meta.get(k)]
    if meta.get("id") and not re.fullmatch(r"SOP-[A-Z]{2,4}-\d{3}", meta["id"]):
        problems.append(f"ID {meta['id']} is not SOP-<DEPT>-<NNN>")
    if meta.get("id") and not path.name.startswith(meta["id"] + "-"):
        problems.append(f"file name should start with {meta['id']}-")

    heads = re.findall(r"^## (\d+)\. (.+)$", body, re.M)
    if [int(n) for n, _ in heads] != list(range(1, len(heads) + 1)):
        problems.append("sections are not numbered 1..N in order")
    if len(heads) < 3 or heads[0][1] != "PURPOSE" or heads[1][1] != "SCOPE" or heads[-1][1] != "DOCUMENT CONTROL":
        problems.append("sections must start PURPOSE, SCOPE and end DOCUMENT CONTROL")
    if any(h != h.upper() for _, h in heads):
        problems.append("section headings must be in capitals")

    history = body.split("**Revision History**", 1)
    versions = [cells(l)[0] for l in history[1].splitlines() if l.startswith("|")][2:] if len(history) == 2 else []
    if not versions:
        problems.append("no Revision History table")
    elif versions[-1] != meta.get("version"):
        problems.append(f"version {meta.get('version')} doesn't match last Revision History row {versions[-1]}")
    elif [version_tuple(v) for v in versions] != sorted(version_tuple(v) for v in versions):
        problems.append("Revision History versions are not ascending")
    meta["_approval"] = cells([l for l in history[1].splitlines() if l.startswith("|")][-1])[-1] if versions else ""
    if problems:
        sys.exit(f"{path.name}: " + "; ".join(problems))
    return meta, body


def build(meta, body):
    rows = [("Document ID", meta["id"]), ("Version", meta["version"]), ("Effective Date", meta["effective_date"]),
            ("Status", meta["status"]), ("Document Owner", meta["document_owner"]),
            ("Process Owner", meta["process_owner"]), ("System of Record", meta["system_of_record"]),
            ("Classification", meta["classification"]), ("Review Frequency", meta["review_frequency"])]
    table = "| Item | Detail |\n| --- | --- |\n" + "\n".join(f"| {k} | {v} |" for k, v in rows)
    approval = ("### Approval\n\n| Approved By | Position | Date |\n| --- | --- | --- |\n|  |  |  |\n\n"
                f"**END OF {meta['id']}**")
    return f"# {meta['id']}: {meta['title']}\n\n{table}\n\n{body}\n\n{approval}\n"


def build_register(sops):
    rows = "\n".join(
        f"| {m['id']} | {m['title']} | {m['wiki_group']} | {m['version']} | {m['effective_date']} | "
        f"{m['process_owner']} | {m['_approval']} |" for m, _ in sorted(sops, key=lambda s: s[0]["id"]))
    return ("# SOP Register\n\n"
            "Every controlled SOP, generated from `references/sops/` in git by `scripts/wiki_sop.py`. "
            "Don't edit this page by hand.\n\n"
            "**Numbering:** SOP-<DEPT>-<NNN>. BD = Business Development, IT = IT Services.\n\n"
            "**Structure:** header table; 1. PURPOSE; 2. SCOPE; numbered procedure sections in capitals; "
            "DOCUMENT CONTROL with Revision History last; Approval block.\n\n"
            "| ID | Title | Group | Version | Effective | Process Owner | Approval |\n"
            "| --- | --- | --- | --- | --- | --- | --- |\n" + rows + "\n")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


# ---------- Wiki API ----------

class Wiki:
    def __init__(self):
        env = load_env(ENV_PATH)
        self.base = env.get("ERPNEXT_URL", "").rstrip("/")
        if not (self.base and env.get("ERPNEXT_API_KEY") and env.get("ERPNEXT_API_SECRET")):
            sys.exit("Missing ERPNEXT_URL, ERPNEXT_API_KEY, or ERPNEXT_API_SECRET in .env")
        self.auth = f"token {env['ERPNEXT_API_KEY']}:{env['ERPNEXT_API_SECRET']}"

    def call(self, path, params=None, body=None):
        url = self.base + path + ("?" + urllib.parse.urlencode(params) if params else "")
        headers = {"Authorization": self.auth, "Accept": "application/json", "User-Agent": "serlink-aios/1.0"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)

    def rpc(self, method, **kwargs):
        return self.call(CR_API + method, body=kwargs).get("message")

    def find(self, doctype, filters, fields):
        return self.call("/api/resource/" + urllib.parse.quote(doctype),
                         {"filters": json.dumps(filters), "fields": json.dumps(fields)})["data"]

    def space(self, space_name):
        spaces = self.find("Wiki Space", [["space_name", "=", space_name]], ["name", "root_group"])
        if not spaces:
            sys.exit(f"Wiki Space '{space_name}' not found, or the AIOS user has no access to it. "
                     "Create it, allow contributions, and give the AIOS user's role Read access.")
        return spaces[0]

    def live(self, first_line, space_id):
        pages = self.find("Wiki Document", [["content", "like", f"{first_line}%"], ["wiki_space", "=", space_id]],
                          ["name", "title", "route", "content", "doc_key"])
        return pages[0] if pages else None


def compare(label, live, page, version=None):
    """Return the live page if it needs publishing, None if current. Exits on a version conflict."""
    if not live:
        print(f"  {label}: new")
        return {}
    if (live["content"] or "").strip() == page.strip():
        print(f"  {label}: current at /{live['route']}")
        return None
    if version:
        match = re.search(r"\|\s*Version\s*\|\s*([\d.]+)\s*\|", live["content"] or "")
        live_version = match.group(1) if match else None
        if live_version and version_tuple(version) < version_tuple(live_version):
            sys.exit(f"  {label}: refused, Wiki has v{live_version}, newer than git. Pull it into git first.")
        if live_version == version:
            sys.exit(f"  {label}: refused, Wiki v{live_version} differs from git at the same version. "
                     "Pull the Wiki edit into git, or bump the version.")
        print(f"  {label}: update v{live_version or '?'} -> v{version} at /{live['route']}")
    else:
        print(f"  {label}: update at /{live['route']}")
    return live


# ---------- Change Request ----------

def open_cr(wiki, space, cr_title):
    for cr in wiki.rpc("list_change_requests", wiki_space=space["name"]) or []:
        if cr.get("title") == cr_title and cr.get("status") in OPEN_STATUSES:
            sys.exit(f"  refused: Change Request {cr['name']} '{cr_title}' is already {cr['status']}.")
    cr = wiki.rpc("create_change_request", wiki_space=space["name"], title=cr_title,
                  description=f"Published from git (commit {git('rev-parse', '--short', 'HEAD')}) by scripts/wiki_sop.py.")
    print(f"  opened Change Request {cr['name']} in '{space['label']}'")
    return cr["name"]


def retire(wiki, space):
    name = open_cr(wiki, space, f"Retire {SOP_GROUP} group (moved to {space['target']})")
    try:
        tree = wiki.rpc("get_cr_tree", name=name)
        group = next((n for n in tree["children"] if n.get("is_group") and n.get("title") == SOP_GROUP), None)
        if not group:
            wiki.rpc("archive_change_request", name=name)
            sys.exit(f"  no '{SOP_GROUP}' group in '{space['label']}'. Archived {name}.")
        wiki.rpc("delete_cr_page", name=name, doc_key=group["doc_key"])
        print(f"  removed group '{SOP_GROUP}' and everything under it")
        wiki.rpc("submit_change_request", name=name)
        print(f"  submitted {name} for review. Approve and merge it in the Wiki.")
    except urllib.error.HTTPError as error:
        print(f"  failed inside Change Request {name}: HTTP {error.code} {error.read().decode(errors='replace')[:300]}")
        wiki.rpc("archive_change_request", name=name)
        sys.exit(1)


def publish(wiki, space, changes, cr_title, top_group):
    for cr in wiki.rpc("list_change_requests", wiki_space=space["name"]) or []:
        if cr.get("title") == cr_title and cr.get("status") in OPEN_STATUSES:
            sys.exit(f"  refused: Change Request {cr['name']} '{cr_title}' is already {cr['status']}.")
    name = open_cr(wiki, space, cr_title)
    try:
        tree = wiki.rpc("get_cr_tree", name=name)
        root_key = tree.get("root_group") or wiki.find(
            "Wiki Document", [["name", "=", space["root_group"]]], ["doc_key"])[0]["doc_key"]
        nodes = {}

        def index(children, parent):
            for n in children:
                nodes[n["doc_key"]] = (n, parent)
                index(n.get("children") or [], n["doc_key"])
        index(tree["children"], root_key)

        def group(title, parent_key):
            for key, (n, parent) in nodes.items():
                if n.get("is_group") and n.get("title") == title and parent == parent_key:
                    return key
            key = wiki.rpc("create_cr_page", name=name, parent_key=parent_key, title=title,
                           slug=slugify(title), is_group=1, content="")
            nodes[key] = ({"doc_key": key, "is_group": 1, "title": title}, parent_key)
            print(f"  added group '{title}'")
            return key

        sops_key = group(top_group, root_key) if top_group else root_key
        for title, group_name, page, live in changes:
            parent = sops_key if group_name is None else group(group_name, sops_key)
            if live and live.get("doc_key") in nodes:
                key = live["doc_key"]
                wiki.rpc("update_cr_page", name=name, doc_key=key, fields={"title": title, "content": page})
                if nodes[key][1] != parent:
                    wiki.rpc("move_cr_page", name=name, doc_key=key, new_parent_key=parent)
                print(f"  updated '{title}'")
            else:
                wiki.rpc("create_cr_page", name=name, parent_key=parent, title=title, slug=slugify(title),
                         content=page, is_published=1)
                print(f"  added '{title}'")
        wiki.rpc("submit_change_request", name=name)
        print(f"  submitted {name} for review. Approve and merge it in the Wiki to publish.")
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")[:300]
        print(f"  failed inside Change Request {name}: HTTP {error.code} {detail}")
        try:
            wiki.rpc("archive_change_request", name=name)
            print(f"  archived {name}")
        except urllib.error.HTTPError:
            print(f"  could not archive {name}; archive it in the Wiki.")
        sys.exit(1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    apply = "--apply" in args
    space_name = args[args.index("--space") + 1] if "--space" in args else DEFAULT_SPACE
    retire_from = args[args.index("--retire-from") + 1] if "--retire-from" in args else None
    if retire_from and retire_from == space_name:
        sys.exit("--retire-from must name a different space from --space, or it would delete the live SOPs.")
    top_group = SOP_GROUP if space_name != DEFAULT_SPACE else None
    if "--all" in args:
        paths = sorted(SRC_DIR.glob("SOP-*.md"))
    else:
        paths = [Path(a) if Path(a).is_absolute() else (ROOT / a).resolve() for a in args if a.endswith(".md")]
    if not paths:
        sys.exit(__doc__)

    sops = [load(p) for p in paths]
    ids = [m["id"] for m, _ in sops]
    if len(set(ids)) != len(ids):
        sys.exit(f"Duplicate SOP IDs: {ids}")
    every = [load(p) for p in sorted(SRC_DIR.glob("SOP-*.md"))]
    if apply:
        dirty = git("status", "--porcelain", "--", *[m["_path"] for m, _ in every])
        if dirty:
            sys.exit("Commit the SOP sources first so each published version maps to a git commit:\n" + dirty)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("APPLYING" if apply else "DRY RUN (pass --apply to open a Change Request)")
    wiki = Wiki()
    space = wiki.space(space_name)
    space["label"] = space_name
    changes = []
    try:
        for meta, body in sops:
            page = build(meta, body)
            (OUT_DIR / f"{meta['id']}.md").write_text(page, encoding="utf-8", newline="\n")
            live = compare(f"{meta['id']} v{meta['version']}", wiki.live(f"# {meta['id']}:", space["name"]), page, meta["version"])
            if live is not None:
                changes.append((f"{meta['id']}: {meta['title']}", meta["wiki_group"], page, live))
        register = build_register(every)
        (OUT_DIR / "SOP-Register.md").write_text(register, encoding="utf-8", newline="\n")
        live = compare(REGISTER_TITLE, wiki.live("# SOP Register", space["name"]), register)
        if live is not None:
            changes.append((REGISTER_TITLE, None, register, live))
    except urllib.error.HTTPError as error:
        sys.exit(f"Cannot read the Wiki (HTTP {error.code}).")

    if retire_from:
        if changes:
            sys.exit(f"  refused: publish and merge every SOP in '{space_name}' before retiring '{retire_from}'.")
        old = wiki.space(retire_from)
        old.update(label=retire_from, target=space_name)
        print(f"  all SOPs are current in '{space_name}'. Ready to retire the {SOP_GROUP} group in '{retire_from}'.")
        if apply:
            retire(wiki, old)
        return
    if not changes:
        print("  nothing to publish")
        return
    sop_changes = [c for c in changes if c[1] is not None]
    if len(sop_changes) == 1:
        meta = next(m for m, _ in sops if sop_changes[0][0].startswith(m["id"] + ":"))
        cr_title = f"{meta['id']} v{meta['version']}: {meta['title']}"
    else:
        labels = [f"{m['id']} v{m['version']}" for m, _ in sops if any(c[0].startswith(m["id"] + ":") for c in sop_changes)]
        cr_title = "SOP update: " + (", ".join(labels) if labels else REGISTER_TITLE)
    print(f"  Change Request title: {cr_title}")
    if apply:
        try:
            publish(wiki, space, changes, cr_title, top_group)
        except urllib.error.HTTPError as error:
            sys.exit(f"Wiki refused (HTTP {error.code}): {error.read().decode(errors='replace')[:300]}")


if __name__ == "__main__":
    main()
