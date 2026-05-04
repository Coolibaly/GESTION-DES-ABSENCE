from flask import Flask, jsonify, request, session, g, send_from_directory
from pathlib import Path
from datetime import datetime
import json, os
from db import get_conn, DB_PATH
from security import load_current_user, login_required, permission_required, verify_password

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / 'frontend'
UPLOAD_DIR = BASE_DIR.parent / 'uploads'

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path='')
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-me')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@app.before_request
def before_request():
    load_current_user()

@app.after_request
def after_request(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response

def db():
    return get_conn()

def json_rows(rows):
    return [dict(r) for r in rows]

def request_data():
    return request.get_json(force=True, silent=False) or {}

def log_action(action, entity_type, entity_id=None, before_data=None, after_data=None):
    conn = db()
    try:
        conn.execute(
            """
            INSERT INTO audit_logs (user_id, action, entity_type, entity_id, before_data, after_data, ip_address, user_agent)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session.get('user_id'),
                action,
                entity_type,
                entity_id,
                json.dumps(before_data, ensure_ascii=False) if before_data is not None else '',
                json.dumps(after_data, ensure_ascii=False) if after_data is not None else '',
                request.headers.get('X-Forwarded-For', request.remote_addr or ''),
                request.headers.get('User-Agent', ''),
            ),
        )
        conn.commit()
    finally:
        conn.close()

def table_config():
    return {
        'departments': {'table': 'departments', 'columns': ['code', 'name', 'description', 'is_active'], 'permission': 'departments.manage'},
        'programs': {'table': 'programs', 'columns': ['department_id', 'code', 'name', 'cycle', 'description', 'is_active'], 'permission': 'programs.manage'},
        'levels': {'table': 'levels', 'columns': ['program_id', 'name', 'order_index', 'is_terminal', 'is_active'], 'permission': 'levels.manage'},
        'academic_years': {'table': 'academic_years', 'columns': ['label', 'start_date', 'end_date', 'is_current'], 'permission': 'academic_years.manage'},
        'semesters': {'table': 'semesters', 'columns': ['academic_year_id', 'level_id', 'label', 'start_date', 'end_date', 'is_current'], 'permission': 'semesters.manage'},
        'groups': {'table': 'groups', 'columns': ['level_id', 'academic_year_id', 'code', 'name', 'capacity', 'is_active'], 'permission': 'groups.manage'},
        'teachers': {'table': 'teachers', 'columns': ['user_id', 'matricule', 'first_name', 'last_name', 'email', 'phone', 'department_id', 'specialty', 'status'], 'permission': 'teachers.manage'},
        'students': {'table': 'students', 'columns': ['user_id', 'matricule', 'first_name', 'last_name', 'gender', 'birth_date', 'birth_place', 'email', 'phone', 'photo_url', 'program_id', 'level_id', 'group_id', 'academic_year_id', 'status'], 'permission': 'students.manage'},
        'staff_members': {'table': 'staff_members', 'columns': ['user_id', 'matricule', 'first_name', 'last_name', 'email', 'phone', 'department_id', 'job_title', 'status'], 'permission': 'staff.manage'},
        'subjects': {'table': 'subjects', 'columns': ['code', 'name', 'program_id', 'level_id', 'semester_id', 'coeff', 'hours_total', 'hours_td', 'hours_tp', 'hours_cm', 'is_active'], 'permission': 'subjects.manage'},
        'rooms': {'table': 'rooms', 'columns': ['code', 'name', 'capacity', 'location', 'is_active'], 'permission': 'rooms.manage'},
        'subject_assignments': {'table': 'subject_assignments', 'columns': ['subject_id', 'teacher_id', 'group_id', 'semester_id', 'academic_year_id', 'status'], 'permission': 'assignments.manage'},
        'course_sessions': {'table': 'course_sessions', 'columns': ['subject_assignment_id', 'room_id', 'session_type', 'start_at', 'end_at', 'status', 'created_by'], 'permission': 'sessions.manage'},
        'attendance_records': {'table': 'attendance_records', 'columns': ['course_session_id', 'student_id', 'status', 'arrival_time', 'note', 'recorded_by'], 'permission': 'attendance.mark'},
        'absence_requests': {'table': 'absence_requests', 'columns': ['attendance_record_id', 'submitted_by', 'reason_type', 'comment', 'status', 'reviewed_by', 'review_comment'], 'permission': 'justifications.review'},
        'system_settings': {'table': 'system_settings', 'columns': ['setting_key', 'setting_value', 'data_type', 'description'], 'permission': 'settings.manage'},
        'users': {'table': 'users', 'columns': ['email', 'username', 'password_hash', 'first_name', 'last_name', 'phone', 'status'], 'permission': 'users.create'},
    }

def fetch_by_id(table, entity_id):
    conn = db()
    try:
        row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (entity_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def coerce_value(v):
    if isinstance(v, bool):
        return int(v)
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        s = v.strip()
        if s.lower() in {"true", "false"}:
            return 1 if s.lower() == "true" else 0
        if s == "":
            return ""
        try:
            if "." in s:
                return float(s)
            return int(s)
        except Exception:
            return s
    return v

def allowed(user, perm):
    if not user:
        return False
    return "super_admin" in user.get("roles", []) or perm in user.get("permissions", [])

def generic_create(entity):
    cfg = table_config()[entity]
    if not allowed(g.current_user, cfg["permission"]):
        return jsonify({"error": "Accès refusé"}), 403
    data = request_data()
    cols = cfg["columns"]
    values = [coerce_value(data.get(c)) for c in cols]
    conn = db()
    try:
        cur = conn.execute(
            f"INSERT INTO {cfg['table']} ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})",
            values,
        )
        conn.commit()
        created = fetch_by_id(cfg['table'], cur.lastrowid)
        log_action("create", entity, cur.lastrowid, None, created)
        return jsonify(created), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

def generic_update(entity, entity_id):
    cfg = table_config()[entity]
    if not allowed(g.current_user, cfg["permission"]):
        return jsonify({"error": "Accès refusé"}), 403
    before = fetch_by_id(cfg['table'], entity_id)
    if not before:
        return jsonify({"error": "Introuvable"}), 404
    data = request_data()
    fields, values = [], []
    for c in cfg["columns"]:
        if c in data:
            fields.append(f"{c} = ?")
            values.append(coerce_value(data.get(c)))
    if not fields:
        return jsonify({"error": "Aucun champ fourni"}), 400
    values.append(entity_id)
    conn = db()
    try:
        conn.execute(f"UPDATE {cfg['table']} SET {', '.join(fields)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?", values)
        conn.commit()
        after = fetch_by_id(cfg['table'], entity_id)
        log_action("update", entity, entity_id, before, after)
        return jsonify(after)
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

def generic_delete(entity, entity_id):
    cfg = table_config()[entity]
    if not allowed(g.current_user, cfg["permission"]):
        return jsonify({"error": "Accès refusé"}), 403
    before = fetch_by_id(cfg['table'], entity_id)
    if not before:
        return jsonify({"error": "Introuvable"}), 404
    conn = db()
    try:
        conn.execute(f"DELETE FROM {cfg['table']} WHERE id = ?", (entity_id,))
        conn.commit()
        log_action("delete", entity, entity_id, before, None)
        return jsonify({"message": "Supprimé"})
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

@app.route("/")
def index():
    return app.send_static_file("index.html")

@app.route("/<path:path>")
def static_proxy(path):
    fp = FRONTEND_DIR / path
    if fp.exists() and fp.is_file():
        return send_from_directory(FRONTEND_DIR, path)
    return app.send_static_file("index.html")

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "db": str(DB_PATH)})

@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request_data()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    if not username or not password:
        return jsonify({"error": "Username et password requis"}), 400
    conn = db()
    try:
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if not user or not verify_password(password, user["password_hash"]):
            return jsonify({"error": "Identifiants invalides"}), 401
        if user["status"] != "active":
            return jsonify({"error": "Compte inactif"}), 403
        session["user_id"] = user["id"]
        conn.execute("UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?", (user["id"],))
        conn.commit()
        load_current_user()
        log_action("login", "users", user["id"], None, {"username": user["username"]})
        return jsonify({"message": "Connexion réussie", "user": g.current_user})
    finally:
        conn.close()

@app.route("/api/auth/logout", methods=["POST"])
@login_required
def logout():
    log_action("logout", "users", session.get("user_id"), None, None)
    session.clear()
    return jsonify({"message": "Déconnecté"})

@app.route("/api/auth/me")
def me():
    return jsonify({"user": g.current_user})

@app.route("/api/dashboard/stats")
@login_required
def dashboard_stats():
    conn = db()
    try:
        stats = {}
        for key, table in [("users","users"), ("students","students"), ("teachers","teachers"), ("subjects","subjects"), ("course_sessions","course_sessions"), ("attendance_records","attendance_records"), ("absence_requests","absence_requests")]:
            stats[key] = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"]
        stats["absent_records"] = conn.execute("SELECT COUNT(*) AS c FROM attendance_records WHERE status = 'absent'").fetchone()["c"]
        stats["late_records"] = conn.execute("SELECT COUNT(*) AS c FROM attendance_records WHERE status = 'late'").fetchone()["c"]
        return jsonify(stats)
    finally:
        conn.close()

@app.route("/api/dashboard/recent-absences")
@login_required
def recent_absences():
    conn = db()
    try:
        rows = conn.execute("""
            SELECT ar.id, ar.status, ar.note, ar.recorded_at,
                   s.matricule AS student_matricule, s.first_name AS student_first_name, s.last_name AS student_last_name,
                   cs.start_at, subj.name AS subject_name
            FROM attendance_records ar
            JOIN students s ON s.id = ar.student_id
            JOIN course_sessions cs ON cs.id = ar.course_session_id
            JOIN subject_assignments sa ON sa.id = cs.subject_assignment_id
            JOIN subjects subj ON subj.id = sa.subject_id
            ORDER BY ar.recorded_at DESC
            LIMIT 10
        """).fetchall()
        return jsonify(json_rows(rows))
    finally:
        conn.close()

@app.route("/api/dashboard/pending-justifications")
@login_required
def pending_justifications():
    conn = db()
    try:
        rows = conn.execute("""
            SELECT j.*, ar.status AS attendance_status, s.first_name AS student_first_name, s.last_name AS student_last_name, s.matricule AS student_matricule
            FROM absence_requests j
            JOIN attendance_records ar ON ar.id = j.attendance_record_id
            JOIN students s ON s.id = ar.student_id
            WHERE j.status IN ('submitted','under_review')
            ORDER BY j.submitted_at DESC
        """).fetchall()
        return jsonify(json_rows(rows))
    finally:
        conn.close()

@app.route("/api/roles")
@login_required
def list_roles():
    return jsonify(json_rows(db().execute("SELECT * FROM roles").fetchall()))

@app.route("/api/permissions")
@login_required
def list_permissions():
    return jsonify(json_rows(db().execute("SELECT * FROM permissions").fetchall()))

@app.route("/api/users")
@login_required
@permission_required("users.create")
def list_users():
    conn = db()
    try:
        rows = conn.execute("""
            SELECT u.*, GROUP_CONCAT(r.code, ', ') AS roles
            FROM users u
            LEFT JOIN user_roles ur ON ur.user_id = u.id
            LEFT JOIN roles r ON r.id = ur.role_id
            GROUP BY u.id
            ORDER BY u.id DESC
        """).fetchall()
        return jsonify(json_rows(rows))
    finally:
        conn.close()

@app.route("/api/users", methods=["POST"])
@login_required
@permission_required("users.create")
def create_user():
    data = request_data()
    for k in ["email", "username", "password", "first_name", "last_name"]:
        if not data.get(k):
            return jsonify({"error": f"{k} requis"}), 400
    conn = db()
    try:
        from werkzeug.security import generate_password_hash
        cur = conn.execute(
            """
            INSERT INTO users (email, username, password_hash, first_name, last_name, phone, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["email"], data["username"], generate_password_hash(data["password"]),
                data["first_name"], data["last_name"], data.get("phone", ""), data.get("status", "active")
            ),
        )
        user_id = cur.lastrowid
        role_codes = data.get("roles") or []
        if isinstance(role_codes, str):
            role_codes = [r.strip() for r in role_codes.split(",") if r.strip()]
        for role_code in role_codes:
            role = conn.execute("SELECT id FROM roles WHERE code = ?", (role_code,)).fetchone()
            if role:
                conn.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)", (user_id, role["id"]))
        conn.commit()
        created = fetch_by_id("users", user_id)
        log_action("create", "users", user_id, None, created)
        return jsonify(created), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

@app.route("/api/users/<int:entity_id>", methods=["PUT"])
@login_required
@permission_required("users.update")
def update_user(entity_id):
    data = request_data()
    conn = db()
    try:
        before = fetch_by_id("users", entity_id)
        if not before:
            return jsonify({"error": "Introuvable"}), 404
        fields, values = [], []
        for field in ["email", "username", "first_name", "last_name", "phone", "status"]:
            if field in data:
                fields.append(f"{field} = ?")
                values.append(data[field])
        if "password" in data and data["password"]:
            from werkzeug.security import generate_password_hash
            fields.append("password_hash = ?")
            values.append(generate_password_hash(data["password"]))
        if fields:
            values.append(entity_id)
            conn.execute(f"UPDATE users SET {', '.join(fields)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?", values)
        if "roles" in data:
            role_codes = data["roles"]
            if isinstance(role_codes, str):
                role_codes = [r.strip() for r in role_codes.split(",") if r.strip()]
            conn.execute("DELETE FROM user_roles WHERE user_id = ?", (entity_id,))
            for role_code in role_codes:
                role = conn.execute("SELECT id FROM roles WHERE code = ?", (role_code,)).fetchone()
                if role:
                    conn.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)", (entity_id, role["id"]))
        conn.commit()
        after = fetch_by_id("users", entity_id)
        log_action("update", "users", entity_id, before, after)
        return jsonify(after)
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()

@app.route("/api/users/<int:entity_id>", methods=["DELETE"])
@login_required
@permission_required("users.delete")
def delete_user(entity_id):
    return generic_delete("users", entity_id)

@app.route("/api/<entity>", methods=["GET", "POST"])
@app.route("/api/<entity>/<int:entity_id>", methods=["PUT", "DELETE"])
@login_required
def crud_dispatch(entity, entity_id=None):
    if entity not in table_config():
        return jsonify({"error": "Entité inconnue"}), 404
    cfg = table_config()[entity]
    if not allowed(g.current_user, cfg["permission"]):
        return jsonify({"error": "Accès refusé"}), 403
    if request.method == "GET":
        conn = db()
        try:
            search = request.args.get("search", "").strip()
            base = f"SELECT * FROM {cfg['table']}"
            params = []
            if search:
                q = " OR ".join([f"CAST({c} AS TEXT) LIKE ?" for c in cfg["columns"]])
                base += f" WHERE {q}"
                params = [f"%{search}%"] * len(cfg["columns"])
            rows = conn.execute(base + " ORDER BY id DESC", params).fetchall()
            return jsonify(json_rows(rows))
        finally:
            conn.close()
    if request.method == "POST":
        return generic_create(entity)
    if request.method == "PUT":
        return generic_update(entity, entity_id)
    if request.method == "DELETE":
        return generic_delete(entity, entity_id)

@app.route("/api/reports/attendance-summary")
@login_required
@permission_required("reports.view")
def report_attendance_summary():
    conn = db()
    try:
        rows = conn.execute("""
            SELECT p.name AS program_name,
                   COUNT(ar.id) AS total_records,
                   SUM(CASE WHEN ar.status = 'present' THEN 1 ELSE 0 END) AS present_count,
                   SUM(CASE WHEN ar.status = 'absent' THEN 1 ELSE 0 END) AS absent_count,
                   SUM(CASE WHEN ar.status = 'late' THEN 1 ELSE 0 END) AS late_count
            FROM attendance_records ar
            JOIN students s ON s.id = ar.student_id
            JOIN programs p ON p.id = s.program_id
            GROUP BY p.id
            ORDER BY p.name
        """).fetchall()
        return jsonify(json_rows(rows))
    finally:
        conn.close()

@app.route("/api/reports/student-history/<int:student_id>")
@login_required
@permission_required("reports.view")
def report_student_history(student_id):
    conn = db()
    try:
        rows = conn.execute("""
            SELECT ar.*, cs.start_at, cs.end_at, subj.name AS subject_name, s.first_name AS student_first_name, s.last_name AS student_last_name
            FROM attendance_records ar
            JOIN course_sessions cs ON cs.id = ar.course_session_id
            JOIN subject_assignments sa ON sa.id = cs.subject_assignment_id
            JOIN subjects subj ON subj.id = sa.subject_id
            JOIN students s ON s.id = ar.student_id
            WHERE ar.student_id = ?
            ORDER BY cs.start_at DESC
        """, (student_id,)).fetchall()
        return jsonify(json_rows(rows))
    finally:
        conn.close()

@app.route("/api/reports/export/<entity>")
@login_required
@permission_required("reports.export")
def export_entity(entity):
    if entity not in table_config():
        return jsonify({"error": "Entité inconnue"}), 404
    conn = db()
    try:
        rows = conn.execute(f"SELECT * FROM {table_config()[entity]['table']}").fetchall()
        return jsonify({"headers": rows[0].keys() if rows else [], "rows": json_rows(rows)})
    finally:
        conn.close()

@app.route("/api/audit-logs")
@login_required
@permission_required("audit.view")
def audit_logs():
    conn = db()
    try:
        rows = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 200").fetchall()
        return jsonify(json_rows(rows))
    finally:
        conn.close()

@app.route("/api/settings")
@login_required
@permission_required("settings.manage")
def settings_list():
    return jsonify(json_rows(db().execute("SELECT * FROM system_settings").fetchall()))

@app.route("/api/settings/<int:entity_id>", methods=["PUT"])
@login_required
@permission_required("settings.manage")
def settings_update(entity_id):
    return generic_update("system_settings", entity_id)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
