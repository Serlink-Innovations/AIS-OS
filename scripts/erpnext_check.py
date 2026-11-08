"""Read-only ERPNext connection test. Prints the API user, versions, and record counts."""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
DOCTYPES = ["Lead", "Opportunity", "Customer", "Quotation", "Sales Invoice", "Project", "Task"]


def load_env(path):
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip("'\"")
    return values


def get(base, auth, method, params=None):
    url = f"{base}/api/method/{method}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        url, headers={"Authorization": auth, "Accept": "application/json", "User-Agent": "serlink-aios"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["message"]


def main():
    env = load_env(ENV_PATH)
    base = env.get("ERPNEXT_URL", "").rstrip("/")
    key = env.get("ERPNEXT_API_KEY")
    secret = env.get("ERPNEXT_API_SECRET")
    if not (base and key and secret):
        sys.exit("Missing ERPNEXT_URL, ERPNEXT_API_KEY, or ERPNEXT_API_SECRET in .env")

    auth = f"token {key}:{secret}"
    try:
        print("Logged in as:", get(base, auth, "frappe.auth.get_logged_user"))
    except urllib.error.HTTPError as error:
        sys.exit(f"Login failed: HTTP {error.code}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach ERPNext: {error.reason}")

    try:
        versions = get(base, auth, "frappe.utils.change_log.get_versions")
        for app, info in versions.items():
            print(f"App: {app} {info.get('version')}")
    except urllib.error.HTTPError as error:
        print(f"Versions: not readable (HTTP {error.code})")

    for doctype in DOCTYPES:
        try:
            print(f"{doctype}: {get(base, auth, 'frappe.client.get_count', {'doctype': doctype})}")
        except urllib.error.HTTPError as error:
            print(f"{doctype}: not readable (HTTP {error.code})")


if __name__ == "__main__":
    main()
