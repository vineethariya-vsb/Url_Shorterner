"""Run on your laptop:  python local.py  then open http://localhost:8000 (data is lost on restart)."""
import os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from app import handler


class Server(BaseHTTPRequestHandler):
    def serve(self):
        length = int(self.headers.get("Content-Length") or 0)
        res = handler({"requestContext": {"http": {"method": self.command}},
                       "rawPath": self.path.split("?")[0],
                       "headers": dict(self.headers),
                       "body": self.rfile.read(length).decode()})
        body = res["body"].encode()
        self.send_response(res["statusCode"])
        for k, v in res["headers"].items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = serve


if __name__ == "__main__":
    print("Open http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Server).serve_forever()
