#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""零依赖静态服务器（只为本地验收用；任何静态托管都可以直接部署本目录）。

    python3 serve.py            # 默认端口 8000，启动后终端打印本机访问地址
    python3 serve.py 8080       # 指定端口
"""
import http.server
import os
import socketserver
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
ROOT = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map,
                          **{".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
                             ".svg": "image/svg+xml", ".css": "text/css; charset=utf-8"})

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    with Server(("127.0.0.1", PORT), Handler) as httpd:
        print("serving %s on port %d (open the local address printed here in a browser)" % (ROOT, PORT))
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
