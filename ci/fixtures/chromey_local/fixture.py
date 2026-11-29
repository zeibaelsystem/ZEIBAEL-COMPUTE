import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

BODY=b'''<!DOCTYPE html><html><body>
<button id="button" onclick="document.getElementById('result').textContent='ZEIBAEL-CHROMEY-CLICKED'">Click</button>
<p id="result">Initial</p></body></html>'''
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body=BODY if self.path=="/" else b""
        self.send_response(200 if self.path=="/" else 404)
        self.send_header("Content-Type","text/html")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self,*_):pass
with ThreadingHTTPServer(("127.0.0.1",18780),Handler) as srv:
    th=threading.Thread(target=srv.serve_forever,daemon=True)
    th.start()
    try:subprocess.run(sys.argv[1:],timeout=65,check=True)
    finally:srv.shutdown();th.join()
