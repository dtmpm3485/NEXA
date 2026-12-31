"""Serve only the NEXA playground page, never the directory or user files."""
import argparse,socket
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
page=Path(__file__).with_name('NEXA-Mobile.html').read_bytes()
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split('?')[0] not in ('/','/NEXA-Mobile.html'):
            self.send_error(404);return
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(page)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Opener-Policy','same-origin')
        self.send_header('Cross-Origin-Embedder-Policy','require-corp')
        self.end_headers();self.wfile.write(page)
args=argparse.ArgumentParser()
args.add_argument('--lan',action='store_true')
args.add_argument('--port',default=8765,type=int)
opt=args.parse_args()
with ThreadingHTTPServer(('0.0.0.0' if opt.lan else '127.0.0.1',opt.port),Handler) as srv:
    print('http://127.0.0.1:%d/'%srv.server_port,flush=True)
    if opt.lan:
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
                s.connect(('192.0.2.1',9));ip=s.getsockname()[0]
                print('LAN: http://%s:%d/'%(ip,srv.server_port),flush=True)
        except OSError:print('Use your local IP address.')
    try:srv.serve_forever()
    except KeyboardInterrupt:pass
