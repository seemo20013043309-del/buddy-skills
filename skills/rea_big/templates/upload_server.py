import http.server, socketserver

class H(http.server.SimpleHTTPRequestHandler):
    def do_PUT(self):
        length = int(self.headers.get('Content-Length', 0))
        path = self.translate_path(self.path)
        with open(path, 'wb') as f:
            remaining = length
            while remaining > 0:
                chunk = self.rfile.read(min(65536, remaining))
                if not chunk:
                    break
                f.write(chunk)
                remaining -= len(chunk)
        self.send_response(201, 'OK')
        self.end_headers()
        self.wfile.write(b'WROTE %d\n' % length)

socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(('0.0.0.0', 8925), H) as httpd:
    httpd.serve_forever()
