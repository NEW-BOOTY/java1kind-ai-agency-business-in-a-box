# Copyright © Devin B. Royal. All Rights Reserved.
"""JAVA1KIND™ AI Agency Business-in-a-Box — J1K-AAB-001"""
import os, sys, secrets
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from flask import (Flask, Blueprint, render_template, request,
                   redirect, url_for, flash, jsonify)
from flask_login import (LoginManager, UserMixin, login_required,
                         login_user, logout_user, current_user)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

try:
    from core.agency_engine import (AgencyEngine, AgencyProfile, ServiceItem,
                                     Client as EngClient, Proposal, ServiceType,
                                     _new_id)
    _engine = AgencyEngine()
    _HAS_ENGINE = True
except Exception as e:
    _HAS_ENGINE = False
    _engine = None

DATA_DIR = os.environ.get("DATA_DIR", str(Path.home() / ".java1kind" / "aab"))
Path(DATA_DIR).mkdir(parents=True, exist_ok=True)

app = Flask(__name__, template_folder="templates")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", secrets.token_hex(32))
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DATA_DIR}/app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["WTF_CSRF_TIME_LIMIT"] = None

db = SQLAlchemy(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "auth.login"

# ── Models ──────────────────────────────────────────────────────────────────

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password_hash = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)

class Agency(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    engine_id = db.Column(db.String(100), default="")
    name = db.Column(db.String(200), nullable=False)
    owner_name = db.Column(db.String(200), default="")
    email = db.Column(db.String(200), default="")
    phone = db.Column(db.String(50), default="")
    website = db.Column(db.String(300), default="")
    tagline = db.Column(db.String(300), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    engine_id = db.Column(db.String(100), default="")
    name = db.Column(db.String(200), nullable=False)
    service_type = db.Column(db.String(50), default="consulting")
    description = db.Column(db.Text, default="")
    base_price = db.Column(db.String(20), default="0.00")
    unit = db.Column(db.String(50), default="project")
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    engine_id = db.Column(db.String(100), default="")
    name = db.Column(db.String(200), nullable=False)
    contact_name = db.Column(db.String(200), default="")
    email = db.Column(db.String(200), default="")
    phone = db.Column(db.String(50), default="")
    company = db.Column(db.String(200), default="")
    industry = db.Column(db.String(100), default="")
    status = db.Column(db.String(50), default="active")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    proposals = db.relationship("ClientProposal", backref="client", lazy="dynamic", cascade="all, delete-orphan")

class ClientProposal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    engine_id = db.Column(db.String(100), default="")
    client_id = db.Column(db.Integer, db.ForeignKey("client.id"), nullable=False)
    title = db.Column(db.String(300), nullable=False)
    status = db.Column(db.String(50), default="draft")
    total = db.Column(db.String(20), default="0.00")
    notes = db.Column(db.Text, default="")
    invoice_id = db.Column(db.String(100), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(uid): return db.session.get(User, int(uid))

# ── Auth ─────────────────────────────────────────────────────────────────────

auth = Blueprint("auth", __name__)

@auth.route("/setup", methods=["GET","POST"])
def setup():
    if User.query.first(): return redirect(url_for("auth.login"))
    if request.method == "POST":
        u = User(name=request.form["name"], email=request.form["email"])
        u.set_password(request.form["password"])
        db.session.add(u); db.session.commit()
        login_user(u)
        flash("Account created. Welcome!", "success")
        return redirect(url_for("main.dashboard"))
    return render_template("setup.html")

@auth.route("/login", methods=["GET","POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("main.dashboard"))
    if not User.query.first(): return redirect(url_for("auth.setup"))
    if request.method == "POST":
        u = User.query.filter_by(email=request.form["email"]).first()
        if u and u.check_password(request.form["password"]):
            login_user(u); return redirect(request.args.get("next") or url_for("main.dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")

@auth.route("/logout")
@login_required
def logout():
    logout_user(); return redirect(url_for("auth.login"))

# ── Main ──────────────────────────────────────────────────────────────────────

main = Blueprint("main", __name__)

@main.route("/")
@login_required
def dashboard():
    agencies = Agency.query.count()
    clients = Client.query.count()
    proposals = ClientProposal.query.count()
    services = Service.query.count()
    recent_clients = Client.query.order_by(Client.created_at.desc()).limit(5).all()
    recent_proposals = ClientProposal.query.order_by(ClientProposal.created_at.desc()).limit(5).all()
    return render_template("dashboard.html",
        agencies=agencies, clients=clients, proposals=proposals, services=services,
        recent_clients=recent_clients, recent_proposals=recent_proposals)

@main.route("/agencies", methods=["GET","POST"])
@login_required
def agencies():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        owner = request.form.get("owner_name","").strip()
        email = request.form.get("email","").strip()
        # Call real engine
        engine_id = ""
        if _HAS_ENGINE:
            try:
                profile = _engine.setup_agency(name, owner, email,
                    phone=request.form.get("phone",""),
                    website=request.form.get("website",""),
                    tagline=request.form.get("tagline",""))
                engine_id = profile.agency_id
            except Exception as ex:
                flash(f"Engine error: {ex}", "error")
                return redirect(url_for("main.agencies"))
        a = Agency(engine_id=engine_id, name=name, owner_name=owner,
                   email=email, phone=request.form.get("phone",""),
                   website=request.form.get("website",""),
                   tagline=request.form.get("tagline",""))
        db.session.add(a); db.session.commit()
        flash(f"Agency '{name}' created.", "success")
        return redirect(url_for("main.agencies"))
    return render_template("agencies.html", agencies=Agency.query.order_by(Agency.created_at.desc()).all())

@main.route("/services", methods=["GET","POST"])
@login_required
def services():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        stype = request.form.get("service_type","consulting")
        price = request.form.get("base_price","0.00")
        engine_id = ""
        if _HAS_ENGINE:
            try:
                svc = _engine.add_service(name, stype, request.form.get("description",""), price,
                                           unit=request.form.get("unit","project"))
                engine_id = svc.service_id
            except Exception as ex:
                flash(f"Engine error: {ex}", "error")
                return redirect(url_for("main.services"))
        s = Service(engine_id=engine_id, name=name, service_type=stype,
                    description=request.form.get("description",""),
                    base_price=price, unit=request.form.get("unit","project"))
        db.session.add(s); db.session.commit()
        flash(f"Service '{name}' added.", "success")
        return redirect(url_for("main.services"))
    return render_template("services.html",
        services=Service.query.order_by(Service.created_at.desc()).all())

@main.route("/clients", methods=["GET","POST"])
@login_required
def clients():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        email = request.form.get("email","").strip()
        engine_id = ""
        if _HAS_ENGINE:
            try:
                c = _engine.add_client(name, request.form.get("contact_name",""), email,
                                        phone=request.form.get("phone",""),
                                        company=request.form.get("company",""),
                                        industry=request.form.get("industry",""))
                engine_id = c.client_id
            except Exception as ex:
                flash(f"Engine error: {ex}", "error")
                return redirect(url_for("main.clients"))
        cl = Client(engine_id=engine_id, name=name,
                    contact_name=request.form.get("contact_name",""),
                    email=email, phone=request.form.get("phone",""),
                    company=request.form.get("company",""),
                    industry=request.form.get("industry",""))
        db.session.add(cl); db.session.commit()
        flash(f"Client '{name}' added.", "success")
        return redirect(url_for("main.clients"))
    return render_template("clients.html",
        clients=Client.query.order_by(Client.created_at.desc()).all())

@main.route("/clients/<int:cid>")
@login_required
def client_detail(cid):
    c = Client.query.get_or_404(cid)
    proposals = c.proposals.order_by(ClientProposal.created_at.desc()).all()
    services = Service.query.filter_by(is_active=True).all()
    return render_template("client_detail.html", client=c, proposals=proposals, services=services)

@main.route("/clients/<int:cid>/proposal", methods=["POST"])
@login_required
def create_proposal(cid):
    c = Client.query.get_or_404(cid)
    title = request.form.get("title","").strip()
    notes = request.form.get("notes","")
    # Build line items from selected services
    line_items = []
    total = "0.00"
    engine_id = ""
    if _HAS_ENGINE and c.engine_id:
        for svc in Service.query.all():
            qty_key = f"qty_{svc.id}"
            qty = request.form.get(qty_key,"0").strip()
            if qty and qty != "0" and svc.engine_id:
                try:
                    line_items.append({"service_id": svc.engine_id, "quantity": int(qty)})
                except ValueError:
                    pass
        if line_items:
            try:
                prop = _engine.create_proposal(c.engine_id, title, line_items, notes=notes)
                engine_id = prop.proposal_id
                total = str(prop.total)
            except Exception as ex:
                flash(f"Engine error: {ex}", "error")
                return redirect(url_for("main.client_detail", cid=cid))
    p = ClientProposal(engine_id=engine_id, client_id=c.id, title=title,
                       total=total, notes=notes)
    db.session.add(p); db.session.commit()
    flash(f"Proposal '{title}' created. Total: ${total}", "success")
    return redirect(url_for("main.client_detail", cid=cid))

@main.route("/proposals/<int:pid>/invoice", methods=["POST"])
@login_required
def create_invoice(pid):
    p = ClientProposal.query.get_or_404(pid)
    if _HAS_ENGINE and p.engine_id:
        try:
            inv = _engine.create_invoice_from_proposal(p.engine_id)
            p.invoice_id = inv.invoice_id
            p.status = "invoiced"
            db.session.commit()
            flash(f"Invoice {inv.invoice_id} created. Amount: ${inv.total}", "success")
            return redirect(url_for("main.client_detail", cid=p.client_id))
        except Exception as ex:
            flash(f"Invoice error: {ex}", "error")
    else:
        p.status = "invoiced"
        db.session.commit()
        flash("Proposal marked as invoiced.", "success")
    return redirect(url_for("main.client_detail", cid=p.client_id))

@main.route("/api/stats")
@login_required
def api_stats():
    return jsonify({
        "agencies": Agency.query.count(),
        "clients": Client.query.count(),
        "services": Service.query.count(),
        "proposals": ClientProposal.query.count(),
        "engine_active": _HAS_ENGINE
    })

app.register_blueprint(auth)
app.register_blueprint(main)

@app.before_request
def first_run_check():
    from flask import request as req
    allowed = ["auth.setup","auth.login","static"]
    if req.endpoint and not any(req.endpoint.startswith(e) for e in allowed):
        if not User.query.first():
            return redirect(url_for("auth.setup"))

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", os.environ.get("FLASK_PORT", 5001)))
    print(f"JAVA1KIND™ AI Agency Business-in-a-Box — http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port)
# Copyright © Devin B. Royal. All Rights Reserved.
