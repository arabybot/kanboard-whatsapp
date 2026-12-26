#!/usr/bin/env python3
"""Drives a real Kanboard, in Docker, through its own pages, with a stand-in for ArabyBot's API.

    python3 tests/e2e.py v1.2.60
"""
import base64
import html
import http.cookiejar
import http.server
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

PLUGIN = pathlib.Path(__file__).resolve().parent.parent
VERSION = sys.argv[1] if len(sys.argv) > 1 else "latest"
SITE = "http://127.0.0.1:8085"
KEY = "abk_test_0123456789"

got, answer = [], {"code": 200, "body": {"id": "m1", "status": "sent"}}


class ArabyBot(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        got.append({"path": self.path, "key": self.headers["Authorization"], **body})
        data = json.dumps(answer["body"]).encode()
        self.send_response(answer["code"])
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


def sent():
    new = got[:]
    got.clear()
    return new


def check(what, good, seen=None):
    print(("ok   " if good else "FAIL ") + what, "" if good else repr(seen)[:1500], flush=True)
    if not good:
        print(docker("logs", "--tail", "40", "kb"))
        sys.exit(1)


def docker(*arguments):
    done = subprocess.run(["docker", *arguments], capture_output=True, text=True)
    return done.stdout + done.stderr


class Browser:
    def __init__(self, name, password):
        self.web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.submit("AuthController", "login", action="check", username=name, password=password)

    def open(self, controller, action, data=None, **query):
        address = f"{SITE}/?" + urllib.parse.urlencode({"controller": controller, "action": action, **query})
        return self.go(address, data)

    def go(self, address, data=None):
        with self.web.open(address, urllib.parse.urlencode(data).encode() if data else None, timeout=30) as page:
            return page.read().decode()

    def submit(self, controller, page, query=None, action=None, **fields):
        """Opens a page and sends the first form on it that goes to the action."""
        query = query or {}
        forms = re.findall(r'<form[^>]*action="([^"]*)"[^>]*>(.*?)</form>', self.open(controller, page, **query), re.S)
        target, form = next((html.unescape(a), f) for a, f in forms if action is None or action in a)
        token = re.search(r'name="csrf_token" value="([^"]+)"', form)[1]
        return self.go(urllib.parse.urljoin(SITE, target), {"csrf_token": token, **fields})


def rpc(login, method, **params):
    request = urllib.request.Request(f"{SITE}/jsonrpc.php", json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(), {
        "Content-Type": "application/json", "Authorization": "Basic " + base64.b64encode(login.encode()).decode()})
    with urllib.request.urlopen(request, timeout=30) as page:
        reply = json.load(page)
    if reply.get("result") in (None, False):
        check(f"{method} works", False, reply)
    return reply["result"]


api = http.server.ThreadingHTTPServer(("0.0.0.0", 0), ArabyBot)
threading.Thread(target=api.serve_forever, daemon=True).start()
work = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PLUGIN, work / "WhatsApp", ignore=shutil.ignore_patterns(".git", "tests"))
config = work / "config.php"
config.write_text(f"<?php\ndefine('WHATSAPP_ARABYBOT_API', 'http://host.docker.internal:{api.server_port}/api/v1/messages/template');\ndefine('LOG_DRIVER', 'stderr');\n")
config.chmod(0o666)
docker("rm", "-f", "kb")
print(docker("run", "-d", "--name", "kb", "-p", "8085:80", "--add-host", "host.docker.internal:host-gateway",
             "-v", f"{config}:/var/www/app/data/config.php", "-v", f"{work / 'WhatsApp'}:/var/www/app/plugins/WhatsApp", f"kanboard/kanboard:{VERSION}").strip()[-200:])
for _ in range(60):
    try:
        urllib.request.urlopen(f"{SITE}/?controller=AuthController&action=login", timeout=5).read()
        break
    except OSError:
        time.sleep(1)

admin = Browser("admin", "admin")
check(f"Kanboard {VERSION}, signed in", "logout" in admin.open("DashboardController", "show"))
page = admin.open("PluginController", "show")
check("the plugin is on, and fits this version", "kanboard-whatsapp" in page and "not compatible" not in page.lower(), page[-3000:])

# Settings
page = admin.submit("ConfigController", "integrations", action="ConfigController", whatsapp_key=KEY, whatsapp_template="", whatsapp_language="", whatsapp_from="+20 100 000 0001",
                    application_url=f"{SITE}/")
check("settings are saved", "Settings saved" in page, page[-2000:])


def test_button():
    link = re.search(r'href="([^"]*WhatsAppController[^"]*)"', admin.open("ConfigController", "integrations"))[1]
    return admin.go(urllib.parse.urljoin(SITE, html.unescape(link)))


check("a test without a number says what to do", "Write your own number first" in test_button() and not sent())
admin.submit("UserViewController", "integrations", {"user_id": 1}, whatsapp_phone="0020 (100) 999-8877")
page = test_button()
message = sent()
check("the test arrives", "Sent. The message" in page and len(message) == 1 and message[0]["to"] == "201009998877" and message[0]["path"] == "/api/v1/messages/template", (page[-1500:], message))
check("with the key, the default template and the sender", (message[0]["key"], message[0]["template"], message[0]["language"], message[0]["from"]) == (f"Bearer {KEY}", "kanboard_task", "en", "201000000001"), message)
answer.update(code=403, body={"success": False, "error_code": "INVALID_KEY", "message": "المفتاح غير مفعّل.", "message_en": "This key <b>is not</b> active."})
page = test_button()
check("a refused test shows the reason, safely", "HTTP 403" in page and "This key" in page and "<b>is not</b>" not in page and KEY not in re.sub(r'<input[^>]*whatsapp_key[^>]*>', "", page), page[-1500:])
answer.update(code=200, body={"id": "m1", "status": "sent"})
sent()

# People
token = f"jsonrpc:{re.search(r'<strong>([0-9a-f]{40,})</strong>', admin.open('ConfigController', 'api'))[1]}"
sara = rpc(token, "createUser", username="sara", password="sara-secret", name="Sara", role="app-user")
project = rpc(token, "createProject", name="Website")
rpc(token, "addProjectUser", project_id=project, user_id=sara, role="project-member")
rpc(token, "addProjectUser", project_id=project, user_id=1, role="project-manager")
her = Browser("sara", "sara-secret")
her.submit("UserViewController", "integrations", {"user_id": sara}, whatsapp_phone="+966 50 123 4567")
her.submit("UserViewController", "notifications", {"user_id": sara}, **{"notification_types[whatsapp]": 1, "notifications_filter": 4})
try:
    her.open("WhatsAppController", "test", plugin="WhatsApp")
    refused = False
except urllib.error.HTTPError as problem:
    refused = problem.code == 403
check("only an administrator can send tests", refused and not sent())

task = rpc("admin:admin", "createTask", title="Fix the checkout", project_id=project, owner_id=sara)
message = sent()
check("a new task", len(message) == 1 and message[0]["to"] == "966501234567" and message[0]["variables"][0] == "Website: Fix the checkout", message)
check("who did what, and the link", message[0]["variables"][1].startswith("admin created the task #1") and re.search(rf"{re.escape(SITE)}/\S*{task}$", message[0]["variables"][1]), message)
rpc(token, "createComment", task_id=task, user_id=1, content="The card form\n\n  stops at step 2.\r\nالدفع لا يعمل " + "x" * 900)
message = sent()
details = message[0]["variables"][1] if message else ""
check("a comment on one line, cut to fit", len(message) == 1 and "The card form stops at step 2. الدفع لا يعمل xxx" in details and "\n" not in details and "… http" in details and len(details) <= 700, message)
rpc(token, "createSubtask", task_id=task, title="Try another card")
message = sent()
check("a subtask by its name", len(message) == 1 and ": Try another card http" in message[0]["variables"][1], message)

# A project's own numbers
admin.submit("ProjectViewController", "integrations", {"project_id": project}, action="updateIntegrations", whatsapp_phones="201001112223, 12, not a phone; 201001112223, +971501234567")
admin.submit("ProjectViewController", "notifications", {"project_id": project}, action="updateNotifications", **{"notification_types[whatsapp]": 1})
rpc(token, "createTask", title="Second", project_id=project)
phones = sorted(m["to"] for m in sent())
check("a project's numbers, each once, without the wrong ones; not to people it does not concern", phones == ["201001112223", "971501234567"], phones)

# Overdue
rpc(token, "createTask", title="Late one", project_id=project, owner_id=sara, date_due="2026-01-05")
sent()
print(docker("exec", "-w", "/var/www/app", "kb", "./cli", "notification:overdue-tasks").strip()[-300:])
message = sent()
check("an overdue task", len(message) == 1 and "Late one" in message[0]["variables"][0] + message[0]["variables"][1] and "overdue" in message[0]["variables"][0], message)

her.submit("UserModificationController", "show", {"user_id": sara}, action="save", id=sara, username="sara", name="Sara", email="", theme="light", timezone="UTC", language="fr_FR", filter="")
rpc("admin:admin", "createTask", title="Une autre", project_id=project, owner_id=sara)
message = [m for m in sent() if m["to"] == "966501234567"]
check("in the language of the person who gets it", len(message) == 1 and "a créé la tâche" in message[0]["variables"][1], message)

# Trouble
answer.update(code=402, body={"success": False, "error_code": "NO_BALANCE", "message": "الرصيد فارغ.", "message_en": "The balance is empty."})
rpc(token, "createTask", title="Still created", project_id=project, owner_id=sara)
api.shutdown()
api.server_close()
rpc(token, "createTask", title="Created too", project_id=project, owner_id=sara)
log = docker("logs", "kb")
check("work goes on, and the log has the reason", "message to 9665...567 not sent: ArabyBot answered HTTP 402. The balance is empty." in log and "ArabyBot could not be reached" in log, log[-1500:])
check("no key and no whole number in the log", KEY not in log and "966501234567" not in log and "201001112223" not in log)

# Languages
for language, word in {"ar_SY": "أرسل تجربة إلى رقمي", "fr_FR": "Envoyer un test à mon numéro"}.items():
    admin.submit("UserModificationController", "show", {"user_id": 1}, action="save", id=1, username="admin", name="", email="", theme="light", timezone="UTC", language=language, filter="")
    page = html.unescape(admin.open("ConfigController", "integrations"))
    check(f"the settings in {language}", word in page, page[-2500:])
errors = [line for line in docker("logs", "kb").splitlines() if re.search(r"PHP (Fatal|Warning|Notice|Deprecated)", line) and "WhatsApp" in line]
check("no PHP warnings", not errors, errors)
docker("rm", "-f", "kb")
print("All good.")
