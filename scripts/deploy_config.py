"""Export a client's deployment config from Notion into Serlink ERPNext toolkit files.

Usage:
  python scripts/deploy_config.py export <slug>           # writes client + users JSON locally
  python scripts/deploy_config.py export <slug> --push    # also copies to the demo VM and runs toolkit validate
  python scripts/deploy_config.py export <slug> --push --host user@vps [--key ~/.ssh/key]

Deploying to a client VPS: export, then from the toolkit repo run
  ./ship.sh user@vps --client ~/.serlink/clients/<slug>.json --users ~/.serlink/clients/<slug>.users.json
Anything still empty is asked for on the server, so gaps in Notion do not block the deploy.

Source: Notion "Client Deployments" and "Deployment Users" databases (see references/notion-api.md).
Output: ~/.serlink/clients/<slug>.json and <slug>.users.json. Kept OUT of this repo on purpose:
the AIOS remote is public, and client data must never be committed.
Secrets are never read or written. They live on the server in /etc/business-suite/<slug>.secrets.
"""
import argparse, datetime, json, pathlib, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEPLOYMENTS_DB = "416b33a9-6fcc-81f4-ad98-e2a82a1f0c6a"
USERS_DB = "416b33a9-6fcc-818d-b095-fc4fc1b47539"
OUT = pathlib.Path.home() / ".serlink" / "clients"
DEMO_KEY = pathlib.Path.home() / ".ssh" / "serlink_demo_vm"
DEMO_HOST = "serlink@192.168.0.50"
SERVER_CLIENTS = "/opt/serlink/clients"
TOOLKIT = "/opt/serlink/toolkit"

tok = next(l.split("=", 1)[1].strip().strip('"') for l in open(ROOT / ".env") if l.startswith("NOTION_API_KEY"))
H = {"Authorization": "Bearer " + tok, "Notion-Version": "2022-06-28", "Content-Type": "application/json"}


def notion(path, body=None, method="POST"):
    r = urllib.request.Request("https://api.notion.com/v1/" + path, method=method, headers=H,
                               data=json.dumps(body).encode() if body is not None else None)
    try:
        return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e:
        sys.exit(f"Notion error {e.code}: {e.read().decode()}")


def val(p):
    """Plain value of a Notion property, or None if empty."""
    k = p["type"]
    v = p[k]
    if k in ("title", "rich_text"):
        s = "".join(a["plain_text"] for a in v).strip()
        return s or None
    if k == "select":
        return v["name"] if v else None
    if k == "multi_select":
        return [o["name"] for o in v]
    if k in ("number", "email", "checkbox"):
        return v
    if k == "relation":
        return [x["id"] for x in v]
    return None


def build(slug):
    rows = notion(f"databases/{DEPLOYMENTS_DB}/query",
                  {"filter": {"property": "Slug", "rich_text": {"equals": slug}}})["results"]
    if len(rows) != 1:
        sys.exit(f"Expected 1 Client Deployments row with slug '{slug}', found {len(rows)}.")
    row = rows[0]
    p = {k: val(v) for k, v in row["properties"].items()}

    https = {"mode": p["HTTPS mode"] or "letsencrypt"}
    if https["mode"] == "letsencrypt":
        https["email"] = p["HTTPS email"] or p["Admin email"]

    client = {
        "schema_version": 1,
        "client": {"name": p["Client"], "slug": slug},
        "industry": p["Industry"],
        "deployment": {
            "method": p["Method"] or "docker",
            "purpose": "production",
            "site_hostname": p["Site hostname"],
            "admin_email": p["Admin email"],
            "version_profile": p["Version profile"] or "v16",
            "https": https,
            "include_hrms": bool(p["Include HRMS"]),
            "secrets_file": f"/etc/business-suite/{slug}.secrets",
            "http_port": 8080,
            "app_repo": "",
            "app_ref": "",
        },
        "localization": {
            "country": "Trinidad and Tobago",
            "currency": "TTD",
            "time_zone": "America/Port_of_Spain",
            "fiscal_year_start": "01-01",
            "date_format": "dd-mm-yyyy",
            "number_format": "#,###.##",
        },
        "companies": [{
            "name": p["Client"],
            "abbr": p["Company abbr"],
            "is_primary": True,
            "has_employees": bool(p["Has employees"]),
            "tax": {
                "vat_registered": bool(p["VAT registered"]),
                "vat_registration_number": p["VAT number"],
                "vat_period_months": int(p["VAT period months"]) if p["VAT period months"] else None,
                "bir_file_number": p["BIR file number"],
                "vat_effective_date": None,
            },
        }],
        "features": {f: True for f in p["Features"]},
        "roles": {"business_roles": None},
        "approval_overrides": {k: v for k, v in {
            "purchase_order_threshold": p["PO approval threshold"],
            "payment_entry_threshold": p["Payment approval threshold"],
        }.items() if v is not None},
        "compliance": {"accept_unverified": []},
        "modules": {"enable_additional": p["Enable modules"], "hide_additional": p["Hide modules"]},
        "security": {"session_expiry": p["Session expiry"] or "08:00:00"},
    }

    urows = notion(f"databases/{USERS_DB}/query",
                   {"filter": {"property": "Client", "relation": {"contains": row["id"]}}})["results"]
    users = {"users": []}
    for u in urows:
        q = {k: val(v) for k, v in u["properties"].items()}
        users["users"].append({
            "email": q["Email"], "first_name": q["First name"] or q["Name"], "last_name": q["Last name"],
            "business_role": q["Business role"], "companies": [p["Client"]],
            "send_welcome_email": bool(q["Send welcome email"]),
        })
    return row, client, users


def gaps(client, users):
    """Fields that are still empty. The toolkit's own validate is the final check."""
    out = []
    for path, v in [("Industry", client["industry"]), ("Site hostname", client["deployment"]["site_hostname"]),
                    ("Admin email", client["deployment"]["admin_email"]),
                    ("Company abbr", client["companies"][0]["abbr"])]:
        if not v:
            out.append(path)
    tax = client["companies"][0]["tax"]
    if tax["vat_registered"] and not tax["vat_period_months"]:
        out.append("VAT period months (from the IRD letter, never guessed)")
    for u in users["users"]:
        for k in ("email", "last_name", "business_role"):
            if not u[k]:
                out.append(f"User {u['first_name']}: {k}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["export"])
    ap.add_argument("slug")
    ap.add_argument("--push", action="store_true", help="Copy to the server and run toolkit validate")
    ap.add_argument("--host", default=DEMO_HOST, help=f"SSH target for --push (default {DEMO_HOST}, the demo VM)")
    ap.add_argument("--key", help="SSH key for --host (default: the demo VM key for the demo VM, else your SSH config)")
    a = ap.parse_args()
    HOST = a.host
    key = a.key or (str(DEMO_KEY) if a.host == DEMO_HOST else None)
    SSH = (["-i", key] if key else []) + ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
    if a.host == DEMO_HOST:
        SSH += ["-o", f"UserKnownHostsFile={pathlib.Path.home() / '.ssh' / 'known_hosts_serlink'}"]

    row, client, users = build(a.slug)
    OUT.mkdir(parents=True, exist_ok=True)
    cf, uf = OUT / f"{a.slug}.json", OUT / f"{a.slug}.users.json"
    cf.write_text(json.dumps(client, indent=2) + "\n")
    uf.write_text(json.dumps(users, indent=2) + "\n")
    print(f"Wrote {cf}\nWrote {uf}")

    missing = gaps(client, users)
    if missing:
        print("Still empty in Notion:\n  - " + "\n  - ".join(missing))

    if a.push:
        tmp = f"/tmp/serlink-{a.slug}"
        subprocess.run(["ssh", *SSH, HOST, f"mkdir -p {tmp}"], check=True, stdin=subprocess.DEVNULL)
        subprocess.run(["scp", *SSH, str(cf), str(uf), f"{HOST}:{tmp}/"], check=True, stdin=subprocess.DEVNULL)
        remote = (f"sudo -n install -d -m 700 {SERVER_CLIENTS} && sudo -n install -m 600 -o root -g root {tmp}/{a.slug}.json {tmp}/{a.slug}.users.json {SERVER_CLIENTS}/ "
                  f"&& rm -rf {tmp} && cd {TOOLKIT} && sudo -n ./toolkit validate --client {SERVER_CLIENTS}/{a.slug}.json")
        res = subprocess.run(["ssh", *SSH, HOST, remote], stdin=subprocess.DEVNULL)
        print(f"Copied to {SERVER_CLIENTS}/ on the deploy server.")
        if res.returncode != 0:
            sys.exit("toolkit validate reported problems (see above). Fix them in Notion and export again, "
                     f"or fill them in on the server: sudo {TOOLKIT}/toolkit deploy --client {SERVER_CLIENTS}/{a.slug}.json")
        notion(f"pages/{row['id']}", {"properties": {
            "Last exported": {"date": {"start": datetime.date.today().isoformat()}}}}, "PATCH")
        print("Validated. Last exported date updated in Notion.")


if __name__ == "__main__":
    main()
