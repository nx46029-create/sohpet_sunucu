import json, os, sqlite3, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

PORT = int(os.environ.get("PORT", "8000"))
DB = os.environ.get("DB_DOSYA", "sohbet.db")
kilit = threading.Lock()

def baglan():
    return sqlite3.connect(DB)

def db_kur():
    c = baglan()
    try:
        c.execute("CREATE TABLE IF NOT EXISTS mesajlar (id INTEGER PRIMARY KEY AUTOINCREMENT, ad TEXT, metin TEXT)")
        c.commit()
    finally:
        c.close()

class Sohbet(BaseHTTPRequestHandler):
    def _json(self, kod, veri):
        g = json.dumps(veri, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(g)))
        self.end_headers()
        self.wfile.write(g)

    def do_GET(self):
        yol = urlparse(self.path).path
        if yol == "/":
            return self._json(200, {"mesaj": "BEONX Sohbet Sunucusu Aktif"})
        if yol != "/mesajlar":
            return self._json(404, {"hata": "yok"})
        with kilit:
            c = baglan()
            try:
                satirlar = c.execute("SELECT ad, metin FROM mesajlar ORDER BY id DESC LIMIT 30").fetchall()
            finally:
                c.close()
        self._json(200, {"mesajlar": [{"ad": a, "metin": m} for a, m in reversed(satirlar)]})

    def do_POST(self):
        if urlparse(self.path).path != "/mesaj":
            return self._json(404, {"hata": "yok"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            v = json.loads(self.rfile.read(n).decode("utf-8"))
            ad = str(v.get("ad", "")).strip()[:16]
            metin = str(v.get("metin", "")).strip()[:90]
        except Exception:
            return self._json(400, {"hata": "gecersiz"})
        if len(ad) < 2 or not metin:
            return self._json(400, {"hata": "bos"})
        with kilit:
            c = baglan()
            try:
                c.execute("INSERT INTO mesajlar (ad, metin) VALUES (?,?)", (ad, metin))
                c.execute("DELETE FROM mesajlar WHERE id NOT IN (SELECT id FROM mesajlar ORDER BY id DESC LIMIT 50)")
                c.commit()
            finally:
                c.close()
        self._json(200, {"tamam": True})

if __name__ == "__main__":
    db_kur()
    ThreadingHTTPServer(("0.0.0.0", PORT), Sohbet).serve_forever()
