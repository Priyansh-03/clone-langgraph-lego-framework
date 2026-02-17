#!/usr/bin/env python3
"""
Simple HTTP Server for Live Trace Monitoring.
Serves trace_viewer.html and streams trace updates via SSE.
"""

import http.server
import socketserver
import os
import time
import json
import threading
from pathlib import Path

PORT = 8000
TRACE_FILE = Path("data/traces/trace.jsonl")

class TraceHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            with open("tools/trace_viewer.html", 'rb') as f:
                self.wfile.write(f.read())
        elif self.path == "/stream":
            self.send_response(200)
            self.send_header('Content-type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'keep-alive')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            self.stream_traces()
        elif self.path.startswith("/data/traces"):
             # Allow serving static trace files if needed
             super().do_GET()
        else:
             # Default to serving from current directory but restricted
             if self.path == "/favicon.ico":
                 self.send_response(404)
                 self.end_headers()
                 return
             self.send_error(404)

    def stream_traces(self):
        """Stream new lines from trace file to client."""
        print(f"Client connected to stream.")
        
        # Determine where to start reading
        # For a "live" feel, we might want to send existing content first, or just tail.
        # Let's send everything first.
        
        try:
            with open(TRACE_FILE, "r") as f:
                # 1. Send existing content
                for line in f:
                    if line.strip():
                        self.wfile.write(f"data: {line}\n\n".encode('utf-8'))
                        self.wfile.flush()
                
                # 2. Tail the file
                f.seek(0, os.SEEK_END)
                while True:
                    line = f.readline()
                    if line:
                        self.wfile.write(f"data: {line}\n\n".encode('utf-8'))
                        self.wfile.flush()
                    else:
                        time.sleep(0.5)
        except BrokenPipeError:
            print("Client disconnected.")
        except Exception as e:
            print(f"Stream error: {e}")

def run_server():
    # Ensure trace file exists
    if not TRACE_FILE.exists():
        TRACE_FILE.parent.mkdir(parents=True, exist_ok=True)
        TRACE_FILE.touch()

    with socketserver.ThreadingTCPServer(("", PORT), TraceHandler) as httpd:
        print(f"Serving Trace Monitor at http://localhost:{PORT}")
        print(f"Watching {TRACE_FILE}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")
            httpd.server_close()

if __name__ == "__main__":
    run_server()
