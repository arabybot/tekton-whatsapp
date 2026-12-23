"""A stand-in for ArabyBot's send API: lets the key abk_test in, and writes each message to a file, one line each.

    standin.py <port> <file>
"""
import http.server
import json
import sys


class ArabyBot(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        known = self.headers["Authorization"] == "Bearer abk_test"
        if known:
            with open(sys.argv[2], "a", encoding="utf-8") as file:
                file.write(json.dumps({"path": self.path, **body}, ensure_ascii=False) + "\n")
        self.send_response(200 if known else 401)
        self.end_headers()
        self.wfile.write(json.dumps({"success": True} if known else {"success": False, "message_en": "The API key is not valid."}).encode())


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("0.0.0.0", int(sys.argv[1])), ArabyBot).serve_forever()
