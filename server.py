import json
import os
import tempfile
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import cgi

from lib import transcribe_file


PORT = int(os.getenv("PORT", "8001"))


def cors_headers():
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "TranscribeServer/0.1"

    def _send(self, code=200, headers=None, body: bytes = b""):
        self.send_response(code)
        all_headers = {"Content-Length": str(len(body)), **cors_headers(), **(headers or {})}
        for k, v in all_headers.items():
            self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_OPTIONS(self):  # noqa: N802
        # CORS preflight
        self._send(204, headers={"Content-Type": "text/plain; charset=utf-8"})

    def do_GET(self):  # noqa: N802
        # No GET routes exposed in the simplified server
        self._send(404, headers={"Content-Type": "text/plain; charset=utf-8"}, body=b"Not Found")

    def do_POST(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/transcribe":
            self._send(404, headers={"Content-Type": "text/plain; charset=utf-8"}, body=b"Not Found")
            return

        # Validate Content-Type
        ctype = self.headers.get("Content-Type", "")
        if not ctype.lower().startswith("multipart/form-data"):
            self._send(415, headers={"Content-Type": "text/plain; charset=utf-8"}, body=b"Expected multipart/form-data with file field 'audio'")
            return

        # Parse multipart body (use cgi for minimal deps)
        try:
            env = {
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": ctype,
                "CONTENT_LENGTH": self.headers.get("Content-Length", "0"),
            }
            form = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ=env)
        except Exception as e:
            msg = f"Failed to parse form: {e}".encode("utf-8", errors="replace")
            self._send(400, headers={"Content-Type": "text/plain; charset=utf-8"}, body=msg)
            return

        if "audio" not in form:
            self._send(400, headers={"Content-Type": "text/plain; charset=utf-8"}, body=b"Missing file field 'audio'")
            return

        fileitem = form["audio"]
        if not getattr(fileitem, "file", None):
            self._send(400, headers={"Content-Type": "text/plain; charset=utf-8"}, body=b"Invalid file upload")
            return

        filename = getattr(fileitem, "filename", "upload") or "upload"
        _, ext = os.path.splitext(filename)

        # Persist to a temp file to pass a path to OpenAI SDK
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=ext or ".mp4") as tmp:
                # If the fileitem stores in a temp file, .file is file-like; copy in chunks.
                while True:
                    chunk = fileitem.file.read(1024 * 1024)
                    if not chunk:
                        break
                    tmp.write(chunk)
                tmp_path = tmp.name

            # Prefer per-request model if provided; otherwise env var; lib has its own default
            model_field = None
            try:
                model_field = form.getvalue("model")
                if isinstance(model_field, (list, tuple)):
                    model_field = model_field[0]
                if model_field:
                    model_field = str(model_field).strip()
            except Exception:
                model_field = None

            model_env = os.getenv("OPENAI_TRANSCRIBE_MODEL")
            chosen_model = model_field or model_env
            text = transcribe_file(tmp_path, model=chosen_model)
        except Exception as e:
            msg = f"Error: {e}".encode("utf-8", errors="replace")
            self._send(500, headers={"Content-Type": "text/plain; charset=utf-8"}, body=msg)
            return
        finally:
            try:
                if 'tmp_path' in locals() and os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass

        # Return plain text by default; many UIs find this convenient
        accept = (self.headers.get("Accept") or "").lower()
        if "application/json" in accept:
            body = json.dumps({"text": text}).encode("utf-8", errors="replace")
            self._send(200, headers={"Content-Type": "application/json; charset=utf-8"}, body=body)
        else:
            body = text.encode("utf-8", errors="replace")
            self._send(200, headers={"Content-Type": "text/plain; charset=utf-8"}, body=body)


def main():
    addr = ("127.0.0.1", PORT)
    httpd = ThreadingHTTPServer(addr, Handler)
    print(f"Transcribe server on http://{addr[0]}:{addr[1]}\nEndpoint: POST /transcribe (multipart/form-data, field: audio, optional: model)\n")
    print("Tip: Set OPENAI_API_KEY in your environment; optionally OPENAI_TRANSCRIBE_MODEL (e.g., wispr-1 or whisper-1).")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
