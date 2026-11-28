"""Publish version-controlled SOPs from references/sops/ to the ERPNext Wiki.

The Markdown sources in git are the master copies. The Wiki holds the published copies in the
"standard-operating-procedures" space, using the house layout:

  SOP-BD-01: Business Development Workflow      group (a sidebar folder; groups show no content, and
                                                only groups may have children)
    SOP-BD-01.0: Overview                       header, PURPOSE, SCOPE, core sections, list of parts,
                                                DOCUMENT CONTROL, approval
    SOP-BD-01.1: Daily Operations               part pages: the procedure sections
    SOP-BD-01.2: ...

Publishing goes through one Wiki Change Request, so the Wiki keeps its own review and revision
history. The script opens and submits it; Kaleb approves and merges it. It never approves or merges.

Checks on every run (a failure stops everything):
- ID is SOP-<DEPT>-<NN>; the file name starts with it.
- Sections are numbered 1..N, in capitals: 1 PURPOSE, 2 SCOPE, last DOCUMENT CONTROL.
- Every `part.N: Title | sections` entry uses real procedure sections, each at most once.
- Header version matches the last Revision History row, in ascending order.
- Against the live Wiki (matched by ID, or the old ID in `replaces`): a newer live version, or the
  same version with different content, is refused. Bump the version or pull the Wiki edit into git.

--apply also refuses uncommitted sources or an already-open Change Request with the same title.
It creates, updates, renames, moves and orders pages, and deletes part pages that no longer exist
in the source.

--retire-from <space> opens a Change Request deleting the "SOPs" group (and everything under it)
from that space, once every SOP is current in the target space.

Usage:
  python scripts/wiki_sop.py --all [--apply]
  python scripts/wiki_sop.py references/sops/SOP-IT-01-server-migration.md [...] [--apply]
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
DEFAULT_SPACE = "standard-operating-procedures"
RETIRE_GROUP = "SOPs"
CR_API = "/api/method/wiki.frappe_wiki.doctype.wiki_change_request.wiki_change_request."
OPEN_STATUSES = {"Draft", "In Review", "Changes Requested", "Approved"}
REQUIRED = ["id", "title", "version", "effective_date", "status", "document_owner", "process_owner",
            "system_of_record", "classification", "review_frequency"]
HEADER = [("Document ID", "id"), ("Version", "version"), ("Effective Date", "effective_date"), ("Status", "status"),
          ("Document Owner", "document_owner"), ("Process Owner", "process_owner"),
          ("System of Record", "system_of_record"), ("Market", "market"), ("Classification", "classification"),
          ("Review Frequency", "review_frequency")]
DOC_CONTROL = ("The master copy is `{path}` in git. To change this SOP, edit that file, add a Revision History "
               "row, bump the version, commit, and publish with `scripts/wiki_sop.py`. Approval is given by "
               "merging the Wiki Change Request. Changes made directly in the Wiki must be copied back into git "
               "before the next release.")


# ---------- SOP sources ----------

def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def version_tuple(v):
    return tuple(int(p) for p in v.split("."))


def slugify(text):
    return re.sub(r"[\s-]+", "-", re.sub(r"[^a-z0-9\s-]", "", text.lower())).strip("-")


def load(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        sys.exit(f"{path.name}: no front matter block.")
    meta = dict(line.split(": ", 1) for line in match.group(1).splitlines() if ": " in line)
    meta["_path"] = path.relative_to(ROOT).as_posix()
    body = match.group(2).strip()
    problems = [f"missing {k}" for k in REQUIRED if not meta.get(k)]
    sop_id = meta.get("id", "")
    if not re.fullmatch(r"SOP-[A-Z]{2,4}-\d{2}", sop_id):
        problems.append(f"ID '{sop_id}' is not SOP-<DEPT>-<NN>")
    if not path.name.startswith(sop_id + "-"):
        problems.append(f"file name should start with {sop_id}-")

    chunks = re.split(r"^(?=## \d+\. )", body, flags=re.M)
    if chunks[0].strip():
        problems.append("text before section 1")
    sections = {}
    for chunk in chunks[1:]:
        m = re.match(r"## (\d+)\. (.+)", chunk)
        sections[int(m.group(1))] = (m.group(2).strip(), chunk.strip())
    nums = list(sections)
    if nums != list(range(1, len(nums) + 1)):
        problems.append("sections are not numbered 1..N in order")
    names = [sections[n][0] for n in nums]
    if len(names) < 3 or names[0] != "PURPOSE" or names[1] != "SCOPE" or names[-1] != "DOCUMENT CONTROL":
        problems.append("sections must start PURPOSE, SCOPE and end DOCUMENT CONTROL")
    if any(n != n.upper() for n in names):
        problems.append("section headings must be in capitals")

    parts, used = [], set()
    for key in sorted((k for k in meta if k.startswith("part.")), key=lambda k: int(k.split(".")[1])):
        number = int(key.split(".")[1])
        title, _, secs = meta[key].partition("|")
        secs = [int(s) for s in secs.split(",") if s.strip()]
        if number != len(parts) + 1:
            problems.append(f"{key}: parts must be numbered 1..N")
        bad = [s for s in secs if s in used or s not in sections or s in (1, 2, nums[-1] if nums else 0)]
        if bad or not secs:
            problems.append(f"{key}: invalid or repeated sections {bad or secs}")
        used.update(secs)
        parts.append((number, title.strip(), secs))

    history = sections.get(nums[-1], ("", ""))[1].split("**Revision History**", 1) if nums else []
    versions = [cells(l)[0] for l in history[1].splitlines() if l.startswith("|")][2:] if len(history) == 2 else []
    if not versions:
        problems.append("no Revision History table in DOCUMENT CONTROL")
    elif versions[-1] != meta.get("version"):
        problems.append(f"version {meta.get('version')} doesn't match last Revision History row {versions[-1]}")
    elif [version_tuple(v) for v in versions] != sorted(version_tuple(v) for v in versions):
        problems.append("Revision History versions are not ascending")
    if problems:
        sys.exit(f"{path.name}: " + "; ".join(problems))
    return {"meta": meta, "sections": sections, "parts": parts, "history": "**Revision History**" + history[1]}


def pages(sop):
    """Return the wiki pages for one SOP: the parent first, then its parts."""
    meta, sections, parts = sop["meta"], sop["sections"], sop["parts"]
    last = max(sections)
    in_parts = {s for _, _, secs in parts for s in secs}
    header = "| Item | Detail |\n| --- | --- |\n" + "\n".join(
        f"| {label} | {meta[key]} |" for label, key in HEADER if meta.get(key))
    core = "\n\n".join(sections[n][1] for n in sorted(sections) if n not in in_parts and n != last)
    part_list = "\n".join(f"- {meta['id']}.{n}: {t} (sections {', '.join(map(str, secs))})" for n, t, secs in parts)
    control = (f"## {last}. DOCUMENT CONTROL\n\n{DOC_CONTROL.format(path=meta['_path'])}\n\n{sop['history'].strip()}\n\n"
               "### Approval\n\n| Approved By | Position | Date |\n| --- | --- | --- |\n|  |  |  |\n\n"
               f"**END OF {meta['id']}**")
    overview = f"{header}\n\n{core}\n\n" + (f"**Parts**\n\n{part_list}\n\n" if parts else "") + control + "\n"
    result = [{"key": "parent", "number": None, "title": f"{meta['id']}: {meta['title']}", "content": "", "group": True},
              {"key": "part.0", "number": 0, "title": f"{meta['id']}.0: Overview", "content": overview}]
    for n, t, secs in parts:
        intro = (f"*Part {n} of {meta['id']}: {meta['title']}, version {meta['version']}. "
                 f"Purpose, scope and document control are in {meta['id']}.0: Overview.*")
        content = intro + "\n\n" + "\n\n".join(sections[s][1] for s in secs) + "\n"
        result.append({"key": f"part.{n}", "number": n, "title": f"{meta['id']}.{n}: {t}", "content": content})
    return result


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
                         {"filters": json.dumps(filters), "fields": json.dumps(fields),
                          "limit_page_length": 1000})["data"]

    def space(self, space_name):
        spaces = self.find("Wiki Space", [["space_name", "=", space_name]], ["name", "root_group", "route"])
        if not spaces:
            sys.exit(f"Wiki Space '{space_name}' not found, or the AIOS user has no access to it.")
        return dict(spaces[0], label=space_name)

    def documents(self, space_id):
        docs = self.find("Wiki Document", [["wiki_space", "=", space_id]],
                         ["name", "title", "route", "content", "doc_key", "parent_wiki_document", "is_group"])
        return [d for d in docs if d["parent_wiki_document"]]


def live_version(content):
    m = re.search(r"\|\s*Version\s*\|\s*([\d.]+)\s*\|", content or "") or \
        re.search(r"\*\*Version:\*\*\s*([\d.]+)", content or "")
    return m.group(1) if m else None


def plan(sop, docs):
    """Match source pages to live pages. Returns (actions, deletions). Exits on a version conflict."""
    meta = sop["meta"]
    ids = [meta["id"]] + ([meta["replaces"]] if meta.get("replaces") else [])
    def match(prefix_suffix):
        for sop_id in ids:
            for d in docs:
                if (d["title"] or "").startswith(f"{sop_id}{prefix_suffix}"):
                    return d
        return None

    actions = []
    for page in pages(sop):
        live = match(":") if page["key"] == "parent" else match(f".{page['number']}:")
        state = "new" if not live else ("current" if (live["content"] or "").strip() == page["content"].strip()
                                        and live["title"] == page["title"]
                                        and bool(live["is_group"]) == bool(page.get("group")) else "update")
        actions.append(dict(page, live=live, state=state))

    parent_live = actions[0]["live"]
    changed = [a for a in actions if a["state"] != "current"]
    version_page = actions[1]["live"] or parent_live
    if version_page and changed:
        lv = live_version(version_page["content"])
        if lv and version_tuple(meta["version"]) < version_tuple(lv):
            sys.exit(f"  {meta['id']}: refused, Wiki has v{lv}, newer than git v{meta['version']}.")
        if lv == meta["version"]:
            sys.exit(f"  {meta['id']}: refused, Wiki v{lv} differs from git at the same version. "
                     "Pull the Wiki edit into git, or bump the version.")

    keep = {a["live"]["name"] for a in actions if a["live"]}
    deletions = []
    if parent_live:
        for d in docs:
            if d["parent_wiki_document"] == parent_live["name"] and d["name"] not in keep:
                if any((d["title"] or "").startswith(f"{i}.") for i in ids):
                    deletions.append(d)
                else:
                    print(f"  {meta['id']}: note, '{d['title']}' sits under this SOP but isn't one of its parts. Left alone.")
    for a in actions[1:]:
        if a["live"] and parent_live and a["live"]["parent_wiki_document"] != parent_live["name"]:
            a["state"] = "update"
    return actions, deletions


def open_cr(wiki, space, cr_title):
    for cr in wiki.rpc("list_change_requests", wiki_space=space["name"]) or []:
        if cr.get("title") == cr_title and cr.get("status") in OPEN_STATUSES:
            sys.exit(f"  refused: Change Request {cr['name']} '{cr_title}' is already {cr['status']}.")
    cr = wiki.rpc("create_change_request", wiki_space=space["name"], title=cr_title,
                  description=f"Published from git (commit {git('rev-parse', '--short', 'HEAD')}) by scripts/wiki_sop.py.")
    print(f"  opened Change Request {cr['name']} in '{space['label']}'")
    return cr["name"]


def abort(wiki, name, error):
    print(f"  failed inside Change Request {name}: HTTP {error.code} {error.read().decode(errors='replace')[:300]}")
    try:
        wiki.rpc("archive_change_request", name=name)
        print(f"  archived {name}")
    except urllib.error.HTTPError:
        print(f"  could not archive {name}; archive it in the Wiki.")
    sys.exit(1)


def publish(wiki, space, work, cr_title):
    name = open_cr(wiki, space, cr_title)
    try:
        tree = wiki.rpc("get_cr_tree", name=name)
        root_key = tree.get("root_group") or wiki.find(
            "Wiki Document", [["name", "=", space["root_group"]]], ["doc_key"])[0]["doc_key"]
        where = {}

        def index(children, parent):
            for n in children:
                where[n["doc_key"]] = parent
                index(n.get("children") or [], n["doc_key"])
        index(tree["children"], root_key)

        sop_keys = []
        for sop, actions, deletions in work:
            parent_key = None
            part_keys = []
            for a in actions:
                target_parent = root_key if a["key"] == "parent" else parent_key
                live = a["live"]
                if live and live["doc_key"] in where:
                    key = live["doc_key"]
                    if a["state"] != "current":
                        fields = {"title": a["title"], "content": a["content"], "is_group": int(bool(a.get("group")))}
                        if live["title"] != a["title"]:
                            fields["slug"] = slugify(a["title"])
                        wiki.rpc("update_cr_page", name=name, doc_key=key, fields=fields)
                        print(f"  updated '{a['title']}'")
                    if where[key] != target_parent:
                        wiki.rpc("move_cr_page", name=name, doc_key=key, new_parent_key=target_parent)
                        print(f"  moved '{a['title']}'")
                else:
                    key = wiki.rpc("create_cr_page", name=name, parent_key=target_parent, title=a["title"],
                                   slug=slugify(a["title"]), content=a["content"], is_published=1,
                                   is_group=int(bool(a.get("group"))))
                    print(f"  added '{a['title']}'")
                if a["key"] == "parent":
                    parent_key = key
                else:
                    part_keys.append(key)
            for d in deletions:
                wiki.rpc("delete_cr_page", name=name, doc_key=d["doc_key"])
                print(f"  deleted '{d['title']}'")
            if part_keys:
                wiki.rpc("reorder_cr_children", name=name, parent_key=parent_key, ordered_doc_keys=part_keys)
            sop_keys.append((sop["meta"]["id"], parent_key))

        tree = wiki.rpc("get_cr_tree", name=name)
        ours = {key for _, key in sop_keys}
        others = [n["doc_key"] for n in tree["children"] if n["doc_key"] not in ours]
        ordered = [key for _, key in sorted(sop_keys)] + others
        wiki.rpc("reorder_cr_children", name=name, parent_key=root_key, ordered_doc_keys=ordered)
        wiki.rpc("submit_change_request", name=name)
        print(f"  submitted {name} for review. Approve and merge it in the Wiki to publish.")
    except urllib.error.HTTPError as error:
        abort(wiki, name, error)


def retire(wiki, old, target_label):
    name = open_cr(wiki, old, f"Retire {RETIRE_GROUP} group (moved to {target_label})")
    try:
        tree = wiki.rpc("get_cr_tree", name=name)
        group = next((n for n in tree["children"] if n.get("is_group") and n.get("title") == RETIRE_GROUP), None)
        if not group:
            wiki.rpc("archive_change_request", name=name)
            sys.exit(f"  no '{RETIRE_GROUP}' group in '{old['label']}'. Archived {name}.")
        wiki.rpc("delete_cr_page", name=name, doc_key=group["doc_key"])
        print(f"  removed group '{RETIRE_GROUP}' and everything under it")
        wiki.rpc("submit_change_request", name=name)
        print(f"  submitted {name} for review. Approve and merge it in the Wiki.")
    except urllib.error.HTTPError as error:
        abort(wiki, name, error)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    apply = "--apply" in args
    space_name = args[args.index("--space") + 1] if "--space" in args else DEFAULT_SPACE
    retire_from = args[args.index("--retire-from") + 1] if "--retire-from" in args else None
    if retire_from and retire_from == space_name:
        sys.exit("--retire-from must name a different space from --space, or it would delete the live SOPs.")
    if "--all" in args:
        paths = sorted(SRC_DIR.glob("SOP-*.md"))
    else:
        paths = [Path(a) if Path(a).is_absolute() else (ROOT / a).resolve() for a in args if a.endswith(".md")]
    if not paths:
        sys.exit(__doc__)

    sops = [load(p) for p in paths]
    ids = [s["meta"]["id"] for s in sops] + [s["meta"]["replaces"] for s in sops if s["meta"].get("replaces")]
    if len(set(ids)) != len(ids):
        sys.exit(f"Duplicate SOP IDs: {ids}")
    if apply:
        dirty = git("status", "--porcelain", "--", *[s["meta"]["_path"] for s in sops])
        if dirty:
            sys.exit("Commit the SOP sources first so each published version maps to a git commit:\n" + dirty)

    print("APPLYING" if apply else "DRY RUN (pass --apply to open a Change Request)")
    wiki = Wiki()
    try:
        space = wiki.space(space_name)
        docs = wiki.documents(space["name"])
    except urllib.error.HTTPError as error:
        sys.exit(f"Cannot read the Wiki (HTTP {error.code}).")

    work = []
    for sop in sops:
        actions, deletions = plan(sop, docs)
        m = sop["meta"]
        states = [a["state"] for a in actions]
        print(f"  {m['id']} v{m['version']}: " + (
            "current" if all(s == "current" for s in states) and not deletions else
            f"{states.count('new')} new, {states.count('update')} to update, {states.count('current')} current, "
            f"{len(deletions)} to delete"))
        for a in actions:
            if a["state"] != "current":
                was = f" (now '{a['live']['title']}')" if a["live"] and a["live"]["title"] != a["title"] else ""
                print(f"      {a['state']:6} {a['title']}{was}")
        for d in deletions:
            print(f"      delete {d['title']}")
        if any(a["state"] != "current" for a in actions) or deletions:
            work.append((sop, actions, deletions))

    if retire_from:
        if work:
            sys.exit(f"  refused: publish and merge every SOP in '{space_name}' before retiring '{retire_from}'.")
        old = wiki.space(retire_from)
        print(f"  every SOP is current in '{space_name}'. Ready to retire the {RETIRE_GROUP} group in '{retire_from}'.")
        if apply:
            retire(wiki, old, space_name)
        return
    if not work:
        print("  nothing to publish")
        return
    cr_title = "SOP update: " + ", ".join(f"{s['meta']['id']} v{s['meta']['version']}" for s, _, _ in work)
    print(f"  Change Request title: {cr_title}")
    if apply:
        publish(wiki, space, work, cr_title)


if __name__ == "__main__":
    main()
