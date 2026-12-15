#!/usr/bin/env python3
"""Kleiner Webserver für die Tests: liefert dist/www aus (mit den richtigen Dateitypen für .wasm und .mjs)."""
import http.server
import os
import sys

class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".mjs": "text/javascript", ".opus": "audio/ogg", ".py": "text/plain"}
    def log_message(self, *a):
        pass

os.chdir(sys.argv[1])
server = http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), H)
if sys.argv[2] == "0":                               # Port 0 = irgendein freier; welcher es wurde, steht dann in der ersten Zeile
    print(server.server_address[1], flush=True)
server.serve_forever()
