"""Exercise the real launcher, cookie attributes and exact Origin checks."""
from http.cookies import SimpleCookie
import json
import os
from pathlib import Path
import queue
import socket
import ssl
import subprocess
import sys
import threading
import tempfile
import time
import urllib.request
import urllib.error

ROOT=Path(__file__).resolve().parents[1]

def check_cookie(headers, name, secure):
    cookies = SimpleCookie()
    for header in headers.get_all("Set-Cookie", []):
        cookies.load(header)
    assert set(cookies) == {name}, "Unexpected cookie name"
    cookie = cookies[name]
    assert cookie.value and int(cookie["max-age"]) > 0
    assert cookie["path"] == "/" and not cookie["domain"]
    assert cookie["httponly"] and cookie["samesite"].lower() == "strict"
    assert bool(cookie["secure"]) == secure
    assert name.startswith("__Host-") == secure


def main(mode="localhost", host="127.0.0.1"):
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        port=s.getsockname()[1]
    env=dict(os.environ)
    for k in list(env):
        if k.startswith(("TALLY_", "STRIPE_")) or k in (
            "CODESPACE_NAME", "CODESPACES", "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"
        ):
            env.pop(k)
    env.update(PYTHONUTF8="1", TALLY_DEV_HTTP="0")
    launch_dir=tempfile.TemporaryDirectory(prefix="tallymint-launch-cwd-")
    origin=f"https://localhost:{port}"
    endpoint=origin
    tls=mode=="localhost"
    args=[sys.executable,str(ROOT/"main.py"),"--temporary","--port",str(port),"--host",host]
    if mode=="proxy":
        origin="https://test.example.com"
        env.update(TALLY_DEV_HOST=host,TALLY_DEV_PORT=str(port),TALLY_DEV_HTTP="1",TALLY_DEV_ORIGIN=origin)
        args=[sys.executable,str(ROOT/"main.py"),"--temporary"]
    elif mode=="lan":
        origin=f"http://192.168.20.5:{port}"
        args.extend(("--plain-http","--lan-ip","192.168.20.5"))
    elif mode=="codespaces":
        origin=f"https://tally-test-{port}.app.github.dev"
        env.update(CODESPACES="true",CODESPACE_NAME="tally-test",
                   GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN="app.github.dev")
    if not tls:
        endpoint=f"http://127.0.0.1:{port}"
    proc=subprocess.Popen(args,
        cwd=launch_dir.name,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        text=True,encoding="utf-8")
    lines=queue.Queue()
    def reader():
        for line in proc.stdout:
            lines.put(line.rstrip())
    thread=threading.Thread(target=reader,daemon=True)
    thread.start()
    try:
        cert=password=None
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            try: line=lines.get(timeout=1)
            except queue.Empty:
                if proc.poll() is not None:raise RuntimeError("Launcher exited early")
                continue
            if line.startswith("TLS certificate: "):cert=line.split(": ",1)[1]
            if line.startswith("Temporary admin password: "):password=line.split(": ",1)[1]
            if line=="Tallymint ready.":break
        else:raise RuntimeError("Launcher did not become ready")
        assert password and bool(cert)==tls
        context=ssl.create_default_context(cafile=cert) if tls else None

        def open_with_retry(build):
            for attempt in range(5):
                try:
                    return urllib.request.urlopen(build(),context=context,timeout=10)
                except urllib.error.HTTPError:
                    raise
                except (ConnectionError,urllib.error.URLError):
                    if attempt==4:
                        raise
                    time.sleep(0.2)

        with open_with_retry(lambda: endpoint+"/api/health") as response:
            assert json.load(response)["status"]=="ok"
        with open_with_retry(lambda: endpoint+"/api/signup/options") as response:
            assert json.load(response)["customers"] is True
        secure=mode!="lan"
        with open_with_retry(lambda: endpoint+"/api/demo/session") as response:
            check_cookie(response.headers,"__Host-tallymint-demo" if secure else "tallymint-demo-dev",secure)

        def login(request_origin, fetch_site=None):
            headers={"Content-Type":"application/json"}
            if request_origin is not None:
                headers["Origin"]=request_origin
            if fetch_site:
                headers["Sec-Fetch-Site"]=fetch_site
            def build():
                return urllib.request.Request(endpoint+"/api/admin/login",
                    data=json.dumps({"password":password}).encode(),headers=headers)
            return open_with_retry(build)

        rejected=[(None,None), (origin + ".invalid",None)]
        if mode=="codespaces":
            tunnel_origin=f"http://localhost:{port}"
            # The owner-standard trusted-origin matcher accepts localhost over
            # HTTP in every environment, including the Codespaces preview.
            for fetch_site in ("same-origin", None):
                with login(tunnel_origin, fetch_site) as response:
                    assert json.load(response)["ok"] is True
                    check_cookie(response.headers,"__Host-tallymint-admin",True)
        for bad_origin,fetch_site in rejected:
            try:
                with login(bad_origin,fetch_site):
                    raise AssertionError("Unexpected Origin accepted")
            except urllib.error.HTTPError as exc:
                assert exc.code==403
                exc.close()
        with login(origin) as response:
            assert json.load(response)["ok"] is True
            check_cookie(response.headers,"__Host-tallymint-admin" if secure else "tallymint-admin-dev",secure)
        print(f"PASS {mode} launcher, cookie attributes and exact Origin ({host})")
    finally:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill();proc.wait()
        proc.stdout.close()
        launch_dir.cleanup()

def check_production_rejection():
    env={key:value for key,value in os.environ.items() if not key.startswith(("TALLY_", "STRIPE_"))}
    env.update(TALLY_PRODUCTION="1",TALLY_DEV_INSECURE_HTTP="1")
    result=subprocess.run([sys.executable,"-c","from server import app"],
        cwd=ROOT,env=env,capture_output=True,text=True,timeout=10)
    assert result.returncode != 0
    assert "Development HTTP mode cannot be used in production" in result.stderr
    print("PASS production rejects TALLY_DEV_INSECURE_HTTP")


if __name__=="__main__":
    main()
    main(host="0.0.0.0")  # nosec B104 — disposable CI launcher on an isolated runner
    main("proxy")
    main("lan","0.0.0.0")  # nosec B104 — disposable CI launcher on an isolated runner
    main("codespaces")
    check_production_rejection()
