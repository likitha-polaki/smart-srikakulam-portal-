from flask import Flask, render_template, request, redirect, url_for, flash, session, abort, send_file
from werkzeug.utils import secure_filename
import sqlite3, os, uuid, csv, io
from datetime import datetime
from functools import wraps
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

DB = os.path.join(DATA_DIR, "smart_srikakulam.db")
UPLOAD = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD, exist_ok=True)

UPLOAD = os.path.join("static", "uploads")
os.makedirs(UPLOAD, exist_ok=True)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
ALLOWED = {"jpg","jpeg","png","webp"}
STATUSES = ["Pending", "In Progress", "Resolved", "Rejected"]
CATEGORIES = ["Road Damage", "Garbage", "Drainage", "Water Supply", "Street Light", "Public Sanitation", "Other"]
AREAS = ["Balaga", "Arasavilli", "Day & Night Junction", "GT Road", "New Colony", "Seven Roads Junction", "Srikakulam Town", "Other"]

def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
          phone TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'citizen',
          area TEXT DEFAULT '', active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS complaints(
          id INTEGER PRIMARY KEY AUTOINCREMENT, ticket TEXT UNIQUE NOT NULL, user_id INTEGER,
          name TEXT NOT NULL, phone TEXT NOT NULL, area TEXT NOT NULL, category TEXT NOT NULL,
          description TEXT NOT NULL, photo TEXT DEFAULT '', latitude TEXT DEFAULT '', longitude TEXT DEFAULT '',
          priority TEXT DEFAULT 'Medium', status TEXT DEFAULT 'Pending', assigned_to INTEGER,
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL, feedback TEXT DEFAULT '', rating INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS updates(
          id INTEGER PRIMARY KEY AUTOINCREMENT, complaint_id INTEGER NOT NULL, actor TEXT NOT NULL,
          note TEXT NOT NULL, created_at TEXT NOT NULL
        );
        """)
        # Demo accounts for evaluation; replace with proper password hashing before production.
        defaults=[
          ("Portal Admin","admin@smartskm.local","9000000001","admin123","admin","Srikakulam"),
          ("Municipal Staff","staff@smartskm.local","9000000002","staff123","staff","Balaga"),
          ("Mayor View","mayor@smartskm.local","9000000003","mayor123","mayor","Srikakulam")
        ]
        for row in defaults:
            c.execute("INSERT OR IGNORE INTO users(name,email,phone,password,role,area) VALUES(?,?,?,?,?,?)",row)

def login_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a,**kw):
            if not session.get("uid"): return redirect(url_for("login"))
            if roles and session.get("role") not in roles: abort(403)
            return fn(*a,**kw)
        return wrapper
    return deco

@app.context_processor
def inject():
    return {"current_user":session.get("name"),"current_role":session.get("role")}

@app.route("/")
def home():
    return render_template("index.html", categories=CATEGORIES, areas=AREAS)

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower()
        phone=request.form.get("phone","").strip(); password=request.form.get("password","")
        area=request.form.get("area","")
        if not all([name,email,phone,password]) or len(phone)!=10 or not phone.isdigit():
            flash("Please enter valid details and a 10-digit phone number."); return redirect(url_for("register"))
        try:
            with conn() as c:
                c.execute("INSERT INTO users(name,email,phone,password,role,area) VALUES(?,?,?,?,?,?)",
                          (name,email,phone,password,"citizen",area))
            flash("Account created. Please log in.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("This email is already registered.")
    return render_template("auth.html", mode="register", areas=AREAS)

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form.get("email","").strip().lower(); password=request.form.get("password","")
        with conn() as c: u=c.execute("SELECT * FROM users WHERE email=? AND password=? AND active=1",(email,password)).fetchone()
        if u:
            session.update(uid=u["id"],name=u["name"],role=u["role"],email=u["email"])
            return redirect(url_for("dashboard"))
        flash("Login details are incorrect.")
    return render_template("auth.html",mode="login",areas=AREAS)

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("home"))

@app.route("/dashboard")
@login_required()
def dashboard():
    role=session["role"]
    if role=="mayor": return redirect(url_for("mayor"))
    if role=="admin": return redirect(url_for("admin"))
    if role=="staff": return redirect(url_for("staff"))
    with conn() as c: rows=c.execute("SELECT * FROM complaints WHERE user_id=? ORDER BY id DESC",(session["uid"],)).fetchall()
    return render_template("citizen.html", complaints=rows)

@app.route("/complaint/new",methods=["GET","POST"])
@login_required("citizen")
def new_complaint():
    if request.method=="POST":
        f=request.files.get("photo"); photo=""
        if f and f.filename:
            ext=f.filename.rsplit(".",1)[-1].lower()
            if ext not in ALLOWED: flash("Only JPG, PNG and WEBP images are allowed."); return redirect(url_for("new_complaint"))
            name=uuid.uuid4().hex+"."+ext; f.save(os.path.join(UPLOAD,secure_filename(name))); photo="/static/uploads/"+name
        ticket="SKM-"+uuid.uuid4().hex[:7].upper(); now=datetime.now().strftime("%d-%m-%Y %I:%M %p")
        area=request.form.get("area",""); category=request.form.get("category","")
        description=request.form.get("description","").strip()
        lat=request.form.get("latitude",""); lon=request.form.get("longitude","")
        with conn() as c:
            u=c.execute("SELECT * FROM users WHERE id=?",(session["uid"],)).fetchone()
            c.execute("""INSERT INTO complaints(ticket,user_id,name,phone,area,category,description,photo,latitude,longitude,priority,status,created_at,updated_at)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?,'Pending',?,?)""",
                      (ticket,u["id"],u["name"],u["phone"],area,category,description,photo,lat,lon,
                       request.form.get("priority","Medium"),now,now))
            cid=c.execute("SELECT id FROM complaints WHERE ticket=?",(ticket,)).fetchone()["id"]
            c.execute("INSERT INTO updates(complaint_id,actor,note,created_at) VALUES(?,?,?,?)",(cid,session["name"],"Complaint submitted",now))
        return render_template("success.html",ticket=ticket)
    return render_template("complaint_form.html",categories=CATEGORIES,areas=AREAS)

@app.route("/track",methods=["GET","POST"])
def track():
    item=None; history=[]
    if request.method=="POST":
        ticket=request.form.get("ticket","").strip().upper()
        with conn() as c:
            item=c.execute("SELECT * FROM complaints WHERE ticket=?",(ticket,)).fetchone()
            if item: history=c.execute("SELECT * FROM updates WHERE complaint_id=? ORDER BY id",(item["id"],)).fetchall()
    return render_template("track.html",item=item,history=history,searched=request.method=="POST")

@app.route("/feedback/<int:cid>",methods=["POST"])
@login_required("citizen")
def feedback(cid):
    rating=max(1,min(5,int(request.form.get("rating",5))))
    note=request.form.get("feedback","")[:500]
    with conn() as c:
        c.execute("UPDATE complaints SET rating=?,feedback=? WHERE id=? AND user_id=? AND status='Resolved'",
                  (rating,note,cid,session["uid"]))
    flash("Thank you for your feedback.")
    return redirect(url_for("dashboard"))

@app.route("/admin")
@login_required("admin")
def admin():
    q=request.args.get("q","").strip(); status=request.args.get("status","")
    sql="SELECT complaints.*, users.name AS staff_name FROM complaints LEFT JOIN users ON users.id=complaints.assigned_to WHERE 1=1"
    args=[]
    if q: sql+=" AND (ticket LIKE ? OR area LIKE ? OR category LIKE ?)"; args += [f"%{q}%"]*3
    if status: sql+=" AND complaints.status=?"; args.append(status)
    sql+=" ORDER BY complaints.id DESC"
    with conn() as c:
        rows=c.execute(sql,args).fetchall()
        staff=c.execute("SELECT id,name FROM users WHERE role='staff' AND active=1").fetchall()
        users=c.execute("SELECT id,name,email,phone,role,active FROM users ORDER BY role,name").fetchall()
        stats=stats_for(c)
    return render_template("admin.html",rows=rows,staff=staff,users=users,stats=stats,statuses=STATUSES,q=q,status=status)

def stats_for(c):
    total=c.execute("SELECT COUNT(*) n FROM complaints").fetchone()["n"]
    out={"total":total}
    for s,key in [("Pending","pending"),("In Progress","progress"),("Resolved","resolved"),("Rejected","rejected")]:
        out[key]=c.execute("SELECT COUNT(*) n FROM complaints WHERE status=?",(s,)).fetchone()["n"]
    out["areas"]=c.execute("SELECT area,COUNT(*) n FROM complaints GROUP BY area ORDER BY n DESC").fetchall()
    out["cats"]=c.execute("SELECT category,COUNT(*) n FROM complaints GROUP BY category ORDER BY n DESC").fetchall()
    return out

@app.route("/admin/assign/<int:cid>",methods=["POST"])
@login_required("admin")
def assign(cid):
    sid=request.form.get("staff_id") or None
    with conn() as c:
        c.execute("UPDATE complaints SET assigned_to=?,updated_at=? WHERE id=?",(sid,datetime.now().strftime("%d-%m-%Y %I:%M %p"),cid))
        c.execute("INSERT INTO updates(complaint_id,actor,note,created_at) VALUES(?,?,?,?)",
                  (cid,session["name"],"Assigned to staff member",datetime.now().strftime("%d-%m-%Y %I:%M %p")))
    flash("Staff assignment saved."); return redirect(url_for("admin"))

@app.route("/admin/status/<int:cid>",methods=["POST"])
@login_required("admin","staff")
def status_update(cid):
    status=request.form.get("status")
    if status not in STATUSES: abort(400)
    note=request.form.get("note","").strip() or ("Status changed to "+status)
    with conn() as c:
        c.execute("UPDATE complaints SET status=?,updated_at=? WHERE id=?",
                  (status,datetime.now().strftime("%d-%m-%Y %I:%M %p"),cid))
        c.execute("INSERT INTO updates(complaint_id,actor,note,created_at) VALUES(?,?,?,?)",
                  (cid,session["name"],note,datetime.now().strftime("%d-%m-%Y %I:%M %p")))
    flash("Complaint updated."); return redirect(request.referrer or url_for("dashboard"))

@app.route("/staff")
@login_required("staff")
def staff():
    with conn() as c:
        rows=c.execute("SELECT * FROM complaints WHERE assigned_to=? OR assigned_to IS NULL ORDER BY id DESC",(session["uid"],)).fetchall()
    return render_template("staff.html",rows=rows,statuses=STATUSES)

@app.route("/mayor")
@login_required("mayor","admin")
def mayor():
    with conn() as c: stats=stats_for(c); rows=c.execute("SELECT * FROM complaints ORDER BY id DESC LIMIT 20").fetchall()
    return render_template("mayor.html",stats=stats,rows=rows)

@app.route("/admin/users/toggle/<int:uid>",methods=["POST"])
@login_required("admin")
def toggle_user(uid):
    with conn() as c: c.execute("UPDATE users SET active=CASE active WHEN 1 THEN 0 ELSE 1 END WHERE id=? AND role='staff'",(uid,))
    flash("Staff account updated."); return redirect(url_for("admin"))

@app.route("/reports.csv")
@login_required("admin","mayor")
def reports():
    with conn() as c: rows=c.execute("SELECT ticket,name,phone,area,category,description,priority,status,created_at,updated_at,rating,feedback FROM complaints ORDER BY id DESC").fetchall()
    output=io.StringIO(); w=csv.writer(output); w.writerow(rows[0].keys() if rows else ["No complaints"])
    for r in rows: w.writerow(list(r))
    mem=io.BytesIO(output.getvalue().encode("utf-8-sig")); mem.seek(0)
    return send_file(mem,mimetype="text/csv",as_attachment=True,download_name="smart_srikakulam_report.csv")

@app.errorhandler(413)
def too_large(e):
    flash("Image must be 5 MB or smaller."); return redirect(url_for("new_complaint"))

@app.errorhandler(403)
def forbidden(e): return render_template("message.html",title="Access denied",message="You do not have permission to view this page."),403

init_db()

if __name__=="__main__":
    app.run(debug=True)
