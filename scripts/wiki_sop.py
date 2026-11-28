"""Publish a version-controlled SOP from references/sops/ to the ERPNext Wiki.

The Markdown source in git is the master copy. The Wiki holds the published copy.
Publishing goes through a Wiki Change Request, so the Wiki keeps its own review and
revision history. The script opens and submits the Change Request; Kaleb approves and merges it.

What it does:
- Checks the header version matches the last Revision History row, in ascending order.
- Writes the page to references/sops/wiki/<ID>.md, in the Wiki SOP format.
- Reads the live Wiki and says whether the page is new, needs an update, or is current.
  Same version with different content is refused: bump the version first.
- With --apply: refuses if the source has uncommitted changes (so a published version maps to a
  commit) or a Change Request for this version is already open. Then it opens a Change Request,
  adds an "SOPs" group if missing, creates or updates the page in it, and submits it for review.
  It never approves, merges or deletes.

Usage: python scripts/wiki_sop.py references/sops/SOP-IT-001-server-migration.md [--apply]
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
OUT_DIR = ROOT / "references" / "sops" / "wiki"
SPACE_NAME = "Wiki"
SOP_GROUP = "SOPs"
CR_API = "/api/method/wiki.frappe_wiki.doctype.wiki_change_request.wiki_change_request."
OPEN_STATUSES = {"Draft", "In Review", "Changes Requested", "Approved"}
REQUIRED = ["id", "title", "version", "effective_date", "status", "document_owner", "process_owner",
            "system_of_record", "classification", "review_frequency"]


# ---------- SOP source ----------

def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def version_tuple(v):
    return tuple(int(p) for p in v.split("."))


def parse(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        sys.exit(f"{path} has no front matter block.")
    meta = dict(line.split(": ", 1) for line in match.group(1).splitlines() if ": " in line)
    missing = [k for k in REQUIRED if not meta.get(k)]
    if missing:
        sys.exit(f"Front matter is missing: {', '.join(missing)}")
    return meta, match.group(2).strip()


def check_revisions(meta, body):
    section = body.split("**Revision History**", 1)
    if len(section) < 2:
        sys.exit("No **Revision History** table found.")
    versions = [cells(l)[0] for l in section[1].splitlines() if l.startswith("|")][2:]
    if not versions or versions[-1] != meta["version"]:
        sys.exit(f"Header version {meta['version']} doesn't match the last Revision History row "
                 f"({versions[-1] if versions else 'none'}). Add a revision row when you bump the version.")
    if [version_tuple(v) for v in versions] != sorted(version_tuple(v) for v in versions):
        sys.exit("Revision History versions are not in ascending order.")


def build(meta, body):
    rows = [("Document ID", meta["id"]), ("Version", meta["version"]), ("Effective Date", meta["effective_date"]),
            ("Status", meta["status"]), ("Document Owner", meta["document_owner"]),
            ("Process Owner", meta["process_owner"]), ("System of Record", meta["system_of_record"]),
            ("Classification", meta["classification"]), ("Review Frequency", meta["review_frequency"])]
    table = "| Item | Detail |\n| --- | --- |\n" + "\n".join(f"| {k} | {v} |" for k, v in rows)
    approval = ("### Approval\n\n| Approved By | Position | Date |\n| --- | --- | --- |\n|  |  |  |\n\n"
                f"**END OF {meta['id']}**")
    return f"# {meta['id']}: {meta['title']}\n\n{table}\n\n{body}\n\n{approval}\n"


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

    def space(self):
        spaces = self.find("Wiki Space", [["space_name", "=", SPACE_NAME]], ["name", "root_group"])
        if not spaces:
            sys.exit(f"Wiki Space '{SPACE_NAME}' not found.")
        return spaces[0]

    def live_page(self, meta):
        pages = self.find("Wiki Document", [["content", "like", f"# {meta['id']}:%"]],
                          ["name", "title", "route", "content", "doc_key"])
        return pages[0] if pages else None


def publish(wiki, meta, page, live):
    space = wiki.space()
    cr_title = f"{meta['id']} v{meta['version']}: {meta['title']}"
    for cr in wiki.rpc("list_change_requests", wiki_space=space["name"]) or []:
        if cr.get("title") == cr_title and cr.get("status") in OPEN_STATUSES:
            sys.exit(f"  refused: Change Request {cr['name']} for this version is already {cr['status']}.")

    commit = git("log", "-1", "--format=%h", "--", meta["_path"])
    cr = wiki.rpc("create_change_request", wiki_space=space["name"], title=cr_title,
                  description=f"Published from git ({meta['_path']} @ {commit}) by scripts/wiki_sop.py.")
    name = cr["name"]
    print(f"  opened Change Request {name}")
    try:
        tree = wiki.rpc("get_cr_tree", name=name)
        root_key = tree.get("root_group") or wiki.find(
            "Wiki Document", [["name", "=", space["root_group"]]], ["doc_key"])[0]["doc_key"]
        group = next((n for n in tree["children"] if n.get("is_group") and n.get("title") == SOP_GROUP), None)
        if group:
            group_key, siblings = group["doc_key"], group.get("children") or []
        else:
            group_key = wiki.rpc("create_cr_page", name=name, parent_key=root_key, title=SOP_GROUP,
                                 slug="sops", is_group=1, content="")
            siblings = []
            print(f"  added group '{SOP_GROUP}'")
        page_title = f"{meta['id']}: {meta['title']}"
        existing = live["doc_key"] if live else next(
            (n["doc_key"] for n in siblings if (n.get("title") or "").startswith(meta["id"])), None)
        if existing:
            wiki.rpc("update_cr_page", name=name, doc_key=existing, fields={"title": page_title, "content": page})
            print(f"  updated page '{page_title}'")
        else:
            slug = re.sub(r"[^a-z0-9]+", "-", page_title.lower()).strip("-")
            wiki.rpc("create_cr_page", name=name, parent_key=group_key, title=page_title, slug=slug,
                     content=page, is_published=1)
            print(f"  added page '{page_title}'")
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
    files = [a for a in args if a.endswith(".md")]
    if len(files) != 1:
        sys.exit(__doc__)
    path = Path(files[0]) if Path(files[0]).is_absolute() else (ROOT / files[0]).resolve()
    rel = path.relative_to(ROOT).as_posix()

    meta, body = parse(path)
    meta["_path"] = rel
    check_revisions(meta, body)
    apply = "--apply" in args
    if apply and git("status", "--porcelain", "--", rel):
        sys.exit(f"{rel} has uncommitted changes. Commit it first so this version maps to a git commit.")

    page = build(meta, body)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{meta['id']}.md"
    out.write_text(page, encoding="utf-8", newline="\n")
    print("APPLYING" if apply else "DRY RUN (pass --apply to open a Change Request)")
    print(f"  {meta['id']} v{meta['version']}  '{meta['title']}'")
    print(f"  page: {out.relative_to(ROOT).as_posix()}")

    wiki = Wiki()
    try:
        live = wiki.live_page(meta)
    except urllib.error.HTTPError as error:
        sys.exit(f"Cannot read Wiki Document (HTTP {error.code}).")
    if live:
        match = re.search(r"\|\s*Version\s*\|\s*([\d.]+)\s*\|", live["content"] or "")
        live_version = match.group(1) if match else None
        where = f"'{live['title']}' at /{live['route']}"
        if live_version and version_tuple(meta["version"]) < version_tuple(live_version):
            sys.exit(f"  refused: wiki has v{live_version}, newer than source v{meta['version']}. "
                     "Pull the wiki change into git first.")
        if live_version == meta["version"]:
            if (live["content"] or "").strip() == page.strip():
                print(f"  wiki: v{live_version} is current at {where}. Nothing to do.")
                return
            sys.exit(f"  refused: wiki v{live_version} differs from source v{meta['version']}. "
                     "Either someone edited the wiki copy (pull it into git) or bump the version.")
        print(f"  wiki: update {where} from v{live_version or '?'} to v{meta['version']}")
    else:
        print(f"  wiki: not published yet. Will add it under '{SOP_GROUP}'.")
    if apply:
        try:
            publish(wiki, meta, page, live)
        except urllib.error.HTTPError as error:
            sys.exit(f"Wiki refused (HTTP {error.code}): {error.read().decode(errors='replace')[:300]}")


if __name__ == "__main__":
    main()
