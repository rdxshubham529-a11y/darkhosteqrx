import os, re, random, string, sqlite3, datetime
from flask import Flask, request, jsonify, send_file, Response
import io

app = Flask(__name__)
BASE = "sites"
os.makedirs(BASE, exist_ok=True)

def slugify(name):
    clean = re.sub(r'[^a-z0-9-]+', '-', name.lower().strip()).strip("-") or "mysite"
    clean = re.sub(r'-+', '-', clean)[:40]
    rand = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
    return f"{clean}-{rand}"

def db():
    con = sqlite3.connect("darkhost.db")
    con.execute("CREATE TABLE IF NOT EXISTS sites (id TEXT PRIMARY KEY, name TEXT, file TEXT, size INTEGER, date TEXT, slug TEXT)")
    return con

# --- TERA WAHI FRONTEND, SIRF SCRIPT BADLA HAI ---
FRONTEND = open("index.html", encoding="utf-8").read() if os.path.exists("index.html") else "<h1>index.html missing</h1>"

@app.route("/")
def home():
    return FRONTEND

@app.route("/api/publish", methods=["POST"])
def api_publish():
    # Frontend se file + project name aayega
    f = request.files.get("file")
    project = request.form.get("project","").strip() or "untitled-site"
    if not f:
        return jsonify({"error":"File nahi mili"}), 400
    content = f.read()
    if len(content) > 5*1024*1024:
        return jsonify({"error":"5 MB se badi file"}), 400
    slug = slugify(project)
    with open(os.path.join(BASE, slug+".html"), "wb") as out:
        out.write(content)
    sid = datetime.datetime.now().strftime("%Y%m%d%H%M%S") + slug[:4]
    con = db()
    con.execute("INSERT INTO sites (id,name,file,size,date,slug) VALUES (?,?,?,?,?,?)",
                (sid, project, f.filename, len(content), datetime.datetime.now().strftime("%d %b %Y, %I:%M %p"), slug))
    con.commit(); con.close()
    # YEHI HAI REAL PUBLIC LINK
    public_url = request.host_url.rstrip("/") + "/site/" + slug
    return jsonify({"ok":True, "slug":slug, "url":public_url, "id":sid})

@app.route("/api/sites")
def api_sites():
    con = db()
    rows = con.execute("SELECT id,name,file,size,date,slug FROM sites ORDER BY rowid DESC").fetchall()
    con.close()
    return jsonify([{"id":r[0],"name":r[1],"file":r[2],"size":r[3],"date":r[4],"slug":r[5],"url":request.host_url.rstrip("/")+f"/site/{r[5]}"} for r in rows])

@app.route("/api/download/<sid>")
def api_download(sid):
    con = db()
    row = con.execute("SELECT name, slug FROM sites WHERE id=?", (sid,)).fetchone()
    con.close()
    if not row: return "Not found", 404
    path = os.path.join(BASE, row[1]+".html")
    return send_file(path, as_attachment=True, download_name=row[0]+".html")

@app.route("/api/clear", methods=["POST"])
def api_clear():
    con = db(); con.execute("DELETE FROM sites"); con.commit(); con.close()
    for f in os.listdir(BASE): os.remove(os.path.join(BASE,f))
    return jsonify({"ok":True})

@app.route("/site/<slug>")
def view_site(slug):
    if not re.match(r'^[a-z0-9-]+$', slug): return "404",404
    path = os.path.join(BASE, slug+".html")
    if not os.path.exists(path):
        return "<h1 style='font-family:Arial;text-align:center;padding:80px'>404 - Site Nahi Mili 😢<br><a href='/'>Nayi Site Banao</a></h1>",404
    with open(path,"rb") as fh: data=fh.read()
    return Response(data, mimetype="text/html")

@app.route("/ping")
def ping(): return "OK - DARKHOST LIVE"

if __name__=="__main__":
    app.run(host="0.0.0.0", port=10000)
