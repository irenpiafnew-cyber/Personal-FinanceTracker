"""Мінімальний клієнт Runway Dev (ключ підставляє проксі). Кожен task id пишеться на диск одразу після відправки."""
import json, os, time, urllib.request
API = "https://api.dev.runwayml.com/v1"
HDR = {"Authorization": "Bearer " + os.environ.get("RUNWAYML_API_SECRET", "proxy-injected"),
       "X-Runway-Version": "2024-11-06", "Content-Type": "application/json"}


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, headers=HDR, data=json.dumps(body).encode() if body else None)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"❌ Runway {e.code} {path}: {e.read().decode()[:400]}")


def balance():
    return call("GET", "/organization").get("creditBalance")


def submit(path, body, tag, pend_f):
    pend = json.load(open(pend_f)) if os.path.exists(pend_f) else {}
    if tag in pend:
        return pend[tag]
    tid = call("POST", path, body)["id"]
    pend[tag] = tid
    json.dump(pend, open(pend_f, "w"), indent=2)
    print(f"⏳ {tag} · task {tid}", flush=True)
    return tid


def wait(tid):
    while True:
        t = call("GET", f"/tasks/{tid}")
        if t["status"] == "SUCCEEDED":
            return t["output"]
        if t["status"] in ("FAILED", "CANCELLED"):
            raise SystemExit(f"❌ task {tid}: {t.get('failure') or t['status']} — НЕ перезапускаю автоматично")
        time.sleep(5)


def fetch(url, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    urllib.request.urlretrieve(url, dst)
    print(f"✅ {dst}")
