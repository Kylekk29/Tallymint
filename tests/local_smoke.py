"""Launch main.py and exercise its actual HTTPS API with the local cert."""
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

ROOT=Path(__file__).resolve().parents[1]

def main(host="127.0.0.1"):
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        port=s.getsockname()[1]
    env=dict(os.environ)
    for k in ("CODESPACE_NAME","CODESPACES","GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"):
        env.pop(k,None)
    launch_dir=tempfile.TemporaryDirectory(prefix="tallymint-launch-cwd-")
    proc=subprocess.Popen([sys.executable,str(ROOT/"main.py"),"--temporary","--port",str(port),"--host",host],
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
        assert cert and password
        origin=f"https://localhost:{port}"
        context=ssl.create_default_context(cafile=cert)
        with urllib.request.urlopen(origin+"/api/health",context=context,timeout=10) as response:
            assert json.load(response)["status"]=="ok"
        with urllib.request.urlopen(origin+"/api/signup/options",context=context,timeout=10) as response:
            assert json.load(response)["customers"] is True
        req=urllib.request.Request(origin+"/api/admin/login",data=json.dumps({"password":password}).encode(),
            headers={"Content-Type":"application/json","Origin":origin})
        with urllib.request.urlopen(req,context=context,timeout=10) as response:
            assert json.load(response)["ok"] is True
            assert "__Host-tallymint-admin=" in response.headers["Set-Cookie"]
        print("PASS local HTTPS launcher and admin authentication")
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
