"""Local Chromium DevTools smoke probe. Uses a disposable browser profile."""
import base64
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path


class DevTools:
    def __init__(self, url):
        from urllib.parse import urlsplit

        u = urlsplit(url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=15)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(
            f"GET {u.path} HTTP/1.1\r\nHost: {u.netloc}\r\nUpgrade: websocket\r\n"
            f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n".encode()
        )
        response = b""
        while b"\r\n\r\n" not in response:
            response += self.sock.recv(4096)
        if b" 101 " not in response:
            raise RuntimeError(response)
        self.seq = 0
        self.events = []

    def read(self, n):
        data = b""
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise EOFError()
            data += chunk
        return data

    def send(self, method, params):
        self.seq += 1
        payload = json.dumps({"id": self.seq, "method": method, "params": params}).encode()
        mask = os.urandom(4)
        size = len(payload)
        header = bytes([0x81, 0x80 | (size if size < 126 else 126 if size < 65536 else 127)])
        if size >= 126:
            header += struct.pack("!H" if size < 65536 else "!Q", size)
        self.sock.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))
        return self.seq

    def call(self, method, **params):
        request_id = self.send(method, params)
        while True:
            first, second = self.read(2)
            length = second & 127
            if length == 126:
                length = struct.unpack("!H", self.read(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self.read(8))[0]
            data = self.read(length)
            if first & 15 != 1:
                continue
            message = json.loads(data)
            if message.get("method") == "Runtime.bindingCalled":
                request = json.loads(message["params"]["payload"])
                url = request["url"]
                if not url.startswith("http://127.0.0.1:"):
                    raise RuntimeError("Non-local request blocked")
                options = request.get("options", {})
                body = options.get("body")
                req = urllib.request.Request(url, method=options.get("method", "GET"),
                    data=body.encode() if isinstance(body, str) else None,
                    headers=options.get("headers", {}))
                try:
                    response = urllib.request.urlopen(req, timeout=30)
                except urllib.error.HTTPError as error:
                    response = error
                with response:
                    raw = response.read()
                    if url.endswith("/open"):
                        print("Open status:", json.loads(raw)["project"]["status"], flush=True)
                    result = {"status": response.status, "body": base64.b64encode(raw).decode(),
                              "headers": dict(response.headers.items())}
                self.send("Runtime.evaluate", {"expression":
                    f"window.__resolveBridge({request['id']},{json.dumps(result)})"})
            if message.get("method") == "Fetch.requestPaused":
                print("Bridge:", message["params"]["request"]["url"], flush=True)
            if message.get("method") == "Fetch.requestPaused":
                request = message["params"]["request"]
                url = request["url"]
                if url.startswith("http://127.0.0.1:"):
                    req = urllib.request.Request(url, method=request["method"],
                        data=request.get("postData", "").encode() if request.get("hasPostData") else None,
                        headers={k: v for k, v in request["headers"].items()
                                 if k.lower() not in ("host", "content-length", "accept-encoding")})
                    try:
                        response = urllib.request.urlopen(req, timeout=15)
                    except urllib.error.HTTPError as error:
                        response = error
                    with response:
                        body = base64.b64encode(response.read()).decode()
                        headers = [{"name": k, "value": v} for k, v in response.headers.items()
                                   if k.lower() not in ("content-length", "transfer-encoding", "content-encoding")]
                        self.send("Fetch.fulfillRequest", {"requestId": message["params"]["requestId"],
                            "responseCode": response.status, "responseHeaders": headers, "body": body})
                else:
                    self.send("Fetch.failRequest", {"requestId": message["params"]["requestId"],
                                                   "errorReason": "BlockedByClient"})
            if message.get("id") == request_id:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message.get("result", {})
            self.events.append(message)

    def evaluate(self, expression):
        result = self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"])
        return result["result"].get("value")


def main():
    import argparse
    sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=None)
    parser.add_argument("--output", default="REPOLENS_PHASE_3_EVIDENCE")
    parser.add_argument("--large", action="store_true", help="Use an isolated copy of the Phase 3 large index")
    args = parser.parse_args()
    import uvicorn

    from repolens.ui.server import create_ui_app

    with tempfile.TemporaryDirectory(prefix=".phase3-state-", dir=Path.cwd(), ignore_cleanup_errors=True) as state_dir:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        large_options = {}
        if args.large:
            db = Path(state_dir) / "repolens.db"
            shutil.copy2(".p3large/repolens.db", db)
            large_options = {"db_path": db, "source_path": Path("corpus/repos/typer")}
        server = uvicorn.Server(uvicorn.Config(create_ui_app(data_dir=Path(state_dir), offline=True, **large_options),
                                               host="127.0.0.1", port=port, log_level="warning"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.1)
        try:
            args.url = args.url or f"http://127.0.0.1:{port}/app"
            with urllib.request.urlopen(args.url, timeout=5) as response:
                print("Local server:", response.status, flush=True)
            run_probe(args)
        finally:
            server.should_exit = True
            thread.join(timeout=10)


def run_probe(args):
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    with tempfile.TemporaryDirectory() as profile:
        print("Launching isolated Edge", flush=True)
        proc = subprocess.Popen(
            [edge, "--headless", "--disable-gpu", "--no-proxy-server", "--remote-debugging-port=0",
             f"--user-data-dir={profile}", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            port_file = Path(profile) / "DevToolsActivePort"
            for _ in range(200):
                if port_file.exists():
                    break
                time.sleep(0.1)
            port = port_file.read_text().splitlines()[0]
            print("DevTools port", port, flush=True)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list") as response:
                targets = json.load(response)
            target = next(t for t in targets if t["type"] == "page")
            dev = DevTools(target["webSocketDebuggerUrl"])
            print("Connected to DevTools", flush=True)
            dev.call("Runtime.enable")
            dev.call("Page.enable")
            dev.call("Network.enable")
            dev.call("Runtime.addBinding", name="__localBridge")
            with urllib.request.urlopen(args.url) as response:
                html = response.read().decode()
            base = args.url.rsplit("/", 1)[0]
            def asset(match):
                tag, path = match.group(1), match.group(2)
                with urllib.request.urlopen(base + "/" + path.lstrip("/")) as response:
                    content = response.read().decode()
                return f"<script>{content}</script>" if tag == "script" else f"<style>{content}</style>"
            html = re.sub(r'<(script)\s+src="([^"]+)"[^>]*>\s*</script>|<(link)\s+[^>]*href="([^"]+\.css)"[^>]*>',
                          lambda m: asset(m) if m.group(1) else asset(
                              type("Match", (), {"group": lambda self, n: "link" if n == 1 else m.group(4)})()),
                          html)
            bridge = """<script>
            history.replaceState=()=>{};history.pushState=()=>{};
            {let seq=0;const pending=new Map();
             window.__resolveBridge=(id,r)=>{const resolve=pending.get(id);pending.delete(id);
               resolve(new Response(Uint8Array.from(atob(r.body),c=>c.charCodeAt(0)),{status:r.status,headers:r.headers}));};
             window.fetch=(url,options={})=>new Promise(resolve=>{let id=++seq;pending.set(id,resolve);
               __localBridge(JSON.stringify({id,url:new URL(url,BASE).href,options}));});}
            </script>""".replace("BASE", json.dumps(base + "/"))
            html = html.replace("<head>", "<head>" + bridge, 1)
            frame = dev.call("Page.getFrameTree")["frameTree"]["frame"]["id"]
            dev.call("Page.setDocumentContent", frameId=frame, html=html)
            for _ in range(100):
                if dev.evaluate("document.readyState === 'complete'"):
                    break
                time.sleep(0.1)
            for width, height in [(1440, 900), (1366, 768), (1280, 800), (1024, 768), (390, 844), (1920, 1080)]:
                dev.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
                time.sleep(0.3)
                info = dev.evaluate("""({title:document.title, width:innerWidth,
                  scrollWidth:document.documentElement.scrollWidth,
                  text:document.body.innerText.slice(0,1200)})""")
                assert "ERR_CONNECTION" not in info["text"] and info["title"], info
                print(json.dumps(info))
                if width == 1440:
                    shot = dev.call("Page.captureScreenshot", format="png")["data"]
                    (output / "studio-1440.png").write_bytes(base64.b64decode(shot))
            print("Browser errors:", json.dumps([e for e in dev.events if e.get("method") in
                  ("Runtime.exceptionThrown", "Network.loadingFailed")]))
            if args.large:
                print("Large intake buttons:", dev.evaluate("""[...document.querySelectorAll('button')]
                  .filter(e=>e.getClientRects().length).map(e=>e.textContent.trim()).filter(Boolean).slice(0,25)"""), flush=True)
                dev.evaluate("""[...document.querySelectorAll('button')].find(e=>e.getClientRects().length &&
                  /open workspace|resume/i.test(e.textContent))?.click()""")
            else:
                dev.evaluate("document.querySelector('#btn-try-demo').click()")
            time.sleep(2)
            print("After demo:", dev.evaluate("document.body.innerText.slice(0,900)"), flush=True)
            print("Exceptions:", json.dumps([e for e in dev.events if e.get("method") == "Runtime.exceptionThrown"]), flush=True)
            for _ in range(120):
                if dev.evaluate("!!document.querySelector('#view-workspace')?.offsetParent || !!document.querySelector('#btn-start-asking')?.offsetParent"):
                    break
                time.sleep(0.2)
            if not dev.evaluate("!!document.querySelector('#view-workspace')?.offsetParent"):
                dev.evaluate("document.querySelector('#btn-start-asking').click()")
            for _ in range(70):
                if dev.evaluate("!!document.querySelector('#view-workspace')?.offsetParent"):
                    break
                time.sleep(0.2)
            assert dev.evaluate("!!document.querySelector('#view-workspace')?.offsetParent"), "Workspace did not open"
            print("Workspace:", dev.evaluate("document.body.innerText.slice(0,2500)"))
            shot = dev.call("Page.captureScreenshot", format="png")["data"]
            (output / "workspace-1440.png").write_bytes(base64.b64decode(shot))
            dev.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true}))")
            time.sleep(0.3)
            print("Palette:", dev.evaluate("({visible:!!document.querySelector('#quick-open-input')?.offsetParent,text:document.body.innerText.slice(-1200)})"))
            dev.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))")
            for activity in ["overview", "explore", "ask", "impact", "docs", "learn"]:
                dev.evaluate(f"document.querySelector('[data-activity={activity}]').click()")
                time.sleep(0.8)
                state = dev.evaluate("""({text:document.body.innerText.slice(0,1100),
                  controls:[...document.querySelectorAll('button,input,select,a[href]')]
                    .filter(e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden').length,
                  active:document.querySelector('.activity-btn.active')?.dataset.activity})""")
                print("Activity:", activity, json.dumps(state), flush=True)
                shot = dev.call("Page.captureScreenshot", format="png")["data"]
                (output / f"{activity}-1440.png").write_bytes(base64.b64decode(shot))
                if activity == "explore":
                    print("Explorer controls:", dev.evaluate("""[...document.querySelectorAll('button')]
                      .filter(e=>e.getClientRects().length).map(e=>e.textContent.trim()).filter(Boolean).slice(0,45)"""))
                    dev.evaluate("""[...document.querySelectorAll('button')].find(e=>e.textContent.includes('python/') && e.getClientRects().length)?.click()""")
                    time.sleep(0.3)
                    dev.evaluate("""[...document.querySelectorAll('button')].find(e=>e.textContent.includes('auth.py') && e.getClientRects().length)?.click()""")
                    time.sleep(1)
                    print("Source:", dev.evaluate("document.body.innerText.slice(-1400)"), flush=True)
                    shot = dev.call("Page.captureScreenshot", format="png")["data"]
                    (output / "source-1440.png").write_bytes(base64.b64decode(shot))
                if activity == "ask":
                    dev.evaluate("""{const e=document.querySelector('#ask-input');
                      e.value='Who calls verify?';document.querySelector('#ask-submit').click();}""")
                    time.sleep(1.5)
                    print("Ask result:", dev.evaluate("document.body.innerText.slice(0,2200)"), flush=True)
                    print("Ask controls:", dev.evaluate("""[...document.querySelectorAll('#ask-answer-area button,#ask-answer-area a')]
                      .map(e=>[e.tagName,e.textContent.trim().slice(0,100),e.className,e.getAttribute('href')])"""), flush=True)
                    shot = dev.call("Page.captureScreenshot", format="png")["data"]
                    (output / "ask-result-1440.png").write_bytes(base64.b64decode(shot))
                    dev.evaluate("document.querySelector('#ask-answer-area .file-ref-link').click()")
                    time.sleep(0.7)
                    print("Citation opened:", dev.evaluate("document.body.innerText.includes('python/auth.py (python')"), flush=True)
                    dev.evaluate("""{let e=document.querySelector('#ask-input');e.value='What tests cover it?';
                      document.querySelector('#ask-submit').click();}""")
                    time.sleep(1.5)
                    print("Follow-up:", dev.evaluate("document.body.innerText.includes('What tests cover it?')"), flush=True)
                    dev.evaluate("document.querySelector('#btn-src-lesson').click()")
                    time.sleep(0.8)
                    print("File lesson:", dev.evaluate("document.querySelector('.tab-btn.active')?.dataset.tab"), flush=True)
                    dev.evaluate("window.RepoLensTheme.setMode('light')")
                    time.sleep(0.4)
                    print("Light theme:", dev.evaluate("document.documentElement.dataset.theme"), flush=True)
                    shot = dev.call("Page.captureScreenshot", format="png")["data"]
                    (output / "ask-light-1440.png").write_bytes(base64.b64decode(shot))
                    dev.evaluate("window.RepoLensTheme.setMode('dark')")
            dev.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true}))")
            dev.evaluate("""{let e=document.querySelector('#quick-open-input');e.value='auth.py';
                          e.dispatchEvent(new Event('input',{bubbles:true}));}""")
            time.sleep(0.8)
            print("Palette results:", dev.evaluate("document.querySelector('#quick-open-results').innerText.slice(0,400)"), flush=True)
            dev.evaluate("document.querySelector('#quick-open-results button')?.click()")
            time.sleep(0.8)
            print("Palette selection:", dev.evaluate("document.body.innerText.includes('python/auth.py (python')"), flush=True)
            dev.evaluate("document.querySelector('[data-activity=docs]').click()")
            time.sleep(0.7)
            print("Docs controls:", dev.evaluate("""[...document.querySelectorAll('button')].filter(e=>e.getClientRects().length)
              .map(e=>e.textContent.trim()).filter(s=>/generat|download|export/i.test(s)).slice(0,20)"""), flush=True)
            dev.evaluate("document.querySelector('[data-tab=docs]')?.click()")
            time.sleep(0.5)
            dev.evaluate("document.querySelector('#btn-docs-generate')?.click()")
            time.sleep(1)
            print("Docs preview:", dev.evaluate("""[...document.querySelectorAll('button')].filter(e=>e.getClientRects().length)
              .map(e=>e.textContent.trim()).filter(s=>/generat|download|export/i.test(s)).slice(0,20)"""), flush=True)
            dev.evaluate("""{let orig=URL.createObjectURL;URL.createObjectURL=b=>{window.__exportSize=b.size;return orig.call(URL,b)};
              document.addEventListener('click',e=>{if(e.target.closest('a[download]'))e.preventDefault()},true);
              [...document.querySelectorAll('button')].find(e=>e.textContent.trim()==='Download .md')?.click();}""")
            print("Export bytes:", dev.evaluate("window.__exportSize || 0"), flush=True)
            dev.evaluate("document.querySelector('[data-tab=improve]')?.click()")
            time.sleep(1)
            print("Finding controls:", dev.evaluate("""[...document.querySelectorAll('select,button')]
              .filter(e=>e.getClientRects().length && /status|triage|open|dismiss|resolve/i.test(e.textContent))
              .map(e=>[e.tagName,e.id,e.textContent.trim().slice(0,80)]).slice(0,15)"""), flush=True)
            print("Final errors:", json.dumps([e for e in dev.events if e.get("method") in
                  ("Runtime.exceptionThrown", "Network.loadingFailed")]))
        finally:
            proc.terminate()
            proc.wait(timeout=10)


if __name__ == "__main__":
    main()
