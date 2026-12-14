"""Exercise the real launcher over local TLS and HTTP behind a proxy."""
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

def main(host="127.0.0.1", proxy=False):
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        port=s.getsockname()[1]
    env=dict(os.environ)
    for k in ("CODESPACE_NAME","CODESPACES","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"):
        env.pop(k,None)
    launch_dir=tempfile.TemporaryDirectory(prefix="tallymint-launch-cwd-")
    external="https://test.example.com"
    args=[sys.executable,str(ROOT/"main.py"),"--temporary","--port",str(port),"--host",host]
    for key in ("TALLY_DEV_HOST","TALLY_DEV_PORT","TALLY_DEV_HTTP","TALLY_DEV_ORIGIN"):
        env.pop(key,None)
    if proxy:
        env.update(TALLY_DEV_HOST=host,TALLY_DEV_PORT=str(port),TALLY_DEV_HTTP="1",TALLY_DEV_ORIGIN=external)
        args=[sys.executable,str(ROOT/"main.py"),"--temporary"]
    else:
        args.append("--https")
    proc=subprocess.Popen(args,
        cwd=launch_dir.name,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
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
        assert password and (cert is None if proxy else cert)
        origin=external if proxy else f"https://localhost:{port}"
        endpoint=f"http://127.0.0.1:{port}" if proxy else origin
        context=None if proxy else ssl.create_default_context(cafile=cert)
        with urllib.request.urlopen(endpoint+"/api/health",context=context,timeout=10) as response:
            assert json.load(response)["status"]=="ok"
        with urllib.request.urlopen(endpoint+"/api/signup/options",context=context,timeout=10) as response:
            assert json.load(response)["customers"] is True
        req=urllib.request.Request(endpoint+"/api/admin/login",data=json.dumps({"password":password}).encode(),
            headers={"Content-Type":"application/json","Origin":origin})
        with urllib.request.urlopen(req,context=context,timeout=10) as response:
            assert json.load(response)["ok"] is True
            cookie=response.headers["Set-Cookie"]
            assert "__Host-tallymint-admin=" in cookie and "; Secure;" in cookie
        if proxy:
            req=urllib.request.Request(endpoint+"/api/admin/login",data=json.dumps({"password":password}).encode(),
                headers={"Content-Type":"application/json","Origin":"https://other.example.com"})
            try:
                urllib.request.urlopen(req,timeout=10)
            except urllib.error.HTTPError as exc:
                assert exc.code==403
                exc.close()
            else:raise AssertionError("Cross-origin proxy request accepted")
        print("PASS HTTP upstream, exact HTTPS origin and Secure cookies" if proxy else "PASS local HTTPS launcher and admin authentication")
    finally:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill();proc.wait()
        proc.stdout.close()
        launch_dir.cleanup()

if __name__=="__main__":
    main()
    main("0.0.0.0")  # nosec B104 — disposable CI launcher on an isolated runner
    main(proxy=True)
