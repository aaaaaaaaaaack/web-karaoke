import json, re, shutil, socket, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

PORT = 8000
HERE = Path(__file__).parent
CACHE = HERE / "videos"
PAGES = {"/": "index.html", "/join": "join.html"}
YTDLP = [sys.executable, "-m", "yt_dlp", "--no-playlist"]
queue, lock, next_key = [], threading.Lock(), 1
downloads = ThreadPoolExecutor(max_workers=2)


def search(text):
    out = subprocess.run(YTDLP + ["--flat-playlist", "-J", f"ytsearch8:{text} karaoke"],
                         capture_output=True, text=True, timeout=30, check=True).stdout
    return [{"id": v["id"], "title": v.get("title") or v["id"], "channel": v.get("channel") or "",
             "seconds": int(v.get("duration") or 0)} for v in json.loads(out)["entries"]]


def find_video(video_id):
    return next(CACHE.glob(f"*[[]{video_id}].mp4"), None)


def download(item):
    # Try yt-dlp's normal method first, then other YouTube player clients
    for client in ("default", "android", "web_embedded"):
        if find_video(item["id"]):
            break
        subprocess.run(YTDLP + [
            "--extractor-args", f"youtube:player_client={client}",
            "-f", "bv*[height<=720][vcodec^=avc1]+ba[ext=m4a]/b[ext=mp4]",
            "--merge-output-format", "mp4",
            "-o", str(CACHE / "%(title).150B [%(id)s].%(ext)s"),
            f"https://www.youtube.com/watch?v={item['id']}"])
    item["status"] = "ready" if find_video(item["id"]) else "failed"


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, path, kind):
        if not path.is_file():
            return self.send(404, {"error": "Not found"})
        size = path.stat().st_size
        start, end, status = 0, size - 1, 200
        wanted = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if wanted and int(wanted[1]) < size:
            start, status = int(wanted[1]), 206
            end = min(int(wanted[2] or end), end)
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with path.open("rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0 and (chunk := f.read(min(65536, left))):
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except ConnectionError:
            pass

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/api/queue":
            with lock:
                self.send(200, queue)
        elif url.path == "/api/search":
            text = parse_qs(url.query).get("q", [""])[0].strip()[:80]
            try:
                self.send(200, search(text) if text else [])
            except (subprocess.SubprocessError, ValueError, KeyError):
                self.send(502, {"error": "Search failed. Try updating yt-dlp."})
        elif url.path in PAGES:
            self.send_file(HERE / PAGES[url.path], "text/html; charset=utf-8")
        elif match := re.fullmatch(r"/video/([\w-]{11})", url.path):
            self.send_file(find_video(match[1]) or CACHE / "missing", "video/mp4")
        else:
            self.send(404, {"error": "Not found"})

    def do_POST(self):
        global next_key
        is_host = self.client_address[0] == "127.0.0.1"
        try:
            length = int(self.headers.get("Content-Length", 0))
            if self.headers.get("Content-Type") != "application/json" or not 0 <= length <= 2000:
                raise ValueError
            data = json.loads(self.rfile.read(length) or b"{}")
            with lock:
                if self.path == "/api/add":
                    singer = str(data["singer"]).strip()[:40]
                    if not singer or not re.fullmatch(r"[\w-]{11}", str(data["id"])):
                        return self.send(400, {"error": "Enter your name first."})
                    item = {"key": next_key, "id": data["id"], "singer": singer,
                            "song": str(data["title"])[:120], "status": "downloading"}
                    queue.append(item)
                    next_key += 1
                    downloads.submit(download, item)
                    self.send(200, {"ok": True})
                elif self.path == "/api/next" and is_host:
                    ready = queue and queue[0]["status"] == "ready"
                    self.send(200, {"item": queue.pop(0) if ready else None})
                elif self.path == "/api/remove" and is_host:
                    queue[:] = [q for q in queue if q["key"] != data["key"]]
                    self.send(200, {"ok": True})
                else:
                    self.send(403, {"error": "Not allowed"})
        except (ValueError, KeyError, TypeError):
            self.send(400, {"error": "Bad request"})

    def log_message(self, *args):
        pass


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "YOUR-IP"
    finally:
        s.close()


if __name__ == "__main__":
    if not shutil.which("ffmpeg"):
        print("Warning: ffmpeg not found, so many downloads will fail.")
    CACHE.mkdir(exist_ok=True)
    print(f"Player (this computer): http://localhost:{PORT}")
    print(f"Guests (same Wi-Fi):    http://{lan_ip()}:{PORT}/join")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()