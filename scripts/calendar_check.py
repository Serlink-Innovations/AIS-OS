"""Read-only Google Calendar API access.

python scripts/calendar_check.py auth      One-time browser approval. Saves the refresh token to .env.
python scripts/calendar_check.py [days]    Lists calendars and upcoming events. Default is 7 days.
"""
import base64
import hashlib
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
SCOPE = "https://www.googleapis.com/auth/calendar.readonly"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API_BASE = "https://www.googleapis.com/calendar/v3"
AUTH_TIMEOUT_SECONDS = 300


def load_env(path):
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip("'\"")
    return values


def save_env_value(path, name, value):
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    entry = f"{name}={value}"
    for index, line in enumerate(lines):
        if line.strip().startswith(f"{name}="):
            lines[index] = entry
            break
    else:
        lines.append(entry)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def client_credentials(env):
    client_id = env.get("GOOGLE_CLIENT_ID")
    client_secret = env.get("GOOGLE_CLIENT_SECRET")
    if not (client_id and client_secret):
        sys.exit("Missing GOOGLE_CLIENT_ID or GOOGLE_CLIENT_SECRET in .env. See references/google-calendar-api.md")
    return client_id, client_secret


def post_token(fields):
    data = urllib.parse.urlencode(fields).encode()
    request = urllib.request.Request(TOKEN_URL, data=data, headers={"User-Agent": "serlink-aios"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            reason = json.load(error).get("error", "unknown")
        except ValueError:
            reason = "unknown"
        sys.exit(f"Google token request failed: HTTP {error.code} ({reason})")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach Google: {error.reason}")


def wait_for_redirect(server, expected_state):
    result = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" in query or "error" in query:
                if query.get("state", [""])[0] != expected_state:
                    result["error"] = "state mismatch"
                elif "error" in query:
                    result["error"] = query["error"][0]
                else:
                    result["code"] = query["code"][0]
                body = b"Done. You can close this tab."
                self.send_response(200)
            else:
                body = b"Not found."
                self.send_response(404)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server.RequestHandlerClass = Handler
    server.timeout = AUTH_TIMEOUT_SECONDS
    while not result and not server.timed_out:
        server.handle_request()
    return result


class AuthServer(HTTPServer):
    timed_out = False

    def handle_timeout(self):
        self.timed_out = True


def authorize():
    env = load_env(ENV_PATH)
    client_id, client_secret = client_credentials(env)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)

    server = AuthServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    redirect_uri = f"http://127.0.0.1:{server.server_address[1]}"
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    })
    print("Approve access in your browser. Use the business Google account.")
    print("If it doesn't open, visit:", url)
    webbrowser.open(url)
    try:
        result = wait_for_redirect(server, state)
    finally:
        server.server_close()

    if "code" not in result:
        sys.exit(f"Approval failed: {result.get('error', 'timed out')}")

    tokens = post_token({
        "client_id": client_id,
        "client_secret": client_secret,
        "code": result["code"],
        "code_verifier": verifier,
        "grant_type": "authorization_code",
        "redirect_uri": redirect_uri,
    })
    if "refresh_token" not in tokens:
        sys.exit("Google did not return a refresh token. Run auth again.")
    save_env_value(ENV_PATH, "GOOGLE_REFRESH_TOKEN", tokens["refresh_token"])
    print("Saved GOOGLE_REFRESH_TOKEN to .env.")


def access_token(env):
    client_id, client_secret = client_credentials(env)
    refresh_token = env.get("GOOGLE_REFRESH_TOKEN")
    if not refresh_token:
        sys.exit("Missing GOOGLE_REFRESH_TOKEN in .env. Run: python scripts/calendar_check.py auth")
    return post_token({
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    })["access_token"]


def api_list(token, path, params):
    """Return every item from a paged Calendar API list."""
    items = []
    params = dict(params)
    while True:
        request = urllib.request.Request(
            f"{API_BASE}{path}?{urllib.parse.urlencode(params)}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json", "User-Agent": "serlink-aios"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            page = json.load(response)
        items.extend(page.get("items", []))
        if not page.get("nextPageToken"):
            return items
        params["pageToken"] = page["nextPageToken"]


def event_start(event):
    """Return (sort key, display text). All-day events have a date and no time."""
    start = event.get("start", {})
    if "dateTime" in start:
        moment = datetime.fromisoformat(start["dateTime"]).astimezone()
        return moment, moment.strftime("%a %Y-%m-%d %H:%M")
    day = datetime.fromisoformat(start["date"]).replace(tzinfo=timezone.utc)
    return day, day.strftime("%a %Y-%m-%d") + " all day"


def rfc3339(moment):
    return moment.isoformat().replace("+00:00", "Z")


def check(days):
    token = access_token(load_env(ENV_PATH))
    try:
        calendars = api_list(token, "/users/me/calendarList", {"maxResults": 250})
    except urllib.error.HTTPError as error:
        sys.exit(f"Could not list calendars: HTTP {error.code}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach Google Calendar: {error.reason}")

    now = datetime.now(timezone.utc)
    window = {
        "timeMin": rfc3339(now),
        "timeMax": rfc3339(now + timedelta(days=days)),
        "singleEvents": "true",
        "orderBy": "startTime",
        "maxResults": 250,
    }
    upcoming = []
    print(f"Calendars: {len(calendars)}")
    for calendar in calendars:
        name = calendar.get("summaryOverride") or calendar.get("summary", calendar["id"])
        path = f"/calendars/{urllib.parse.quote(calendar['id'], safe='')}/events"
        try:
            events = [e for e in api_list(token, path, window) if e.get("status") != "cancelled"]
        except urllib.error.HTTPError as error:
            print(f"- {name}: not readable (HTTP {error.code})")
            continue
        except urllib.error.URLError as error:
            print(f"- {name}: not reachable ({error.reason})")
            continue
        print(f"- {name}: {len(events)} events in next {days} days")
        upcoming.extend((*event_start(event), event.get("summary", "(no title)"), name) for event in events)

    print()
    for _, when, title, name in sorted(upcoming, key=lambda row: row[0]):
        print(f"{when} | {title} | {name}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argument = sys.argv[1] if len(sys.argv) > 1 else "7"
    if argument == "auth":
        authorize()
    elif argument.isdigit() and int(argument) > 0:
        check(int(argument))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
