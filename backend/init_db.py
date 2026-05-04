import base64
import hashlib
import hmac
import os
from db import get_conn, DB_PATH

ITERATIONS = 120000

def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(
        ITERATIONS,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS programs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id INTEGER NOT NULL,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    cycle TEXT NOT NULL,
    description TEXT DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(department_id) REFERENCES departments(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS levels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    order_index INTEGER NOT NULL DEFAULT 1,
    is_terminal INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(program_id) REFERENCES programs(id) ON DELETE CASCADE,
    UNIQUE(program_id, name)
);

CREATE TABLE IF NOT EXISTS academic_years (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL UNIQUE,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    is_current INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS semesters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    academic_year_id INTEGER NOT NULL,
    level_id INTEGER,
    label TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    is_current INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(academic_year_id) REFERENCES academic_years(id) ON DELETE CASCADE,
    FOREIGN KEY(level_id) REFERENCES levels(id) ON DELETE SET NULL,
    UNIQUE(academic_year_id, label, level_id)
);

CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level_id INTEGER NOT NULL,
    academic_year_id INTEGER NOT NULL,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    capacity INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(level_id) REFERENCES levels(id) ON DELETE CASCADE,
    FOREIGN KEY(academic_year_id) REFERENCES academic_years(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    phone TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    last_login_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS user_roles (
    user_id INTEGER NOT NULL,
    role_id INTEGER NOT NULL,
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY(role_id) REFERENCES roles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role_id INTEGER NOT NULL,
    permission_id INTEGER NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    FOREIGN KEY(role_id) REFERENCES roles(id) ON DELETE CASCADE,
    FOREIGN KEY(permission_id) REFERENCES permissions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS teachers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    matricule TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT DEFAULT '',
    department_id INTEGER,
    specialty TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY(department_id) REFERENCES departments(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    matricule TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    gender TEXT DEFAULT '',
    birth_date TEXT DEFAULT '',
    birth_place TEXT DEFAULT '',
    email TEXT NOT NULL,
    phone TEXT DEFAULT '',
    photo_url TEXT DEFAULT '',
    program_id INTEGER NOT NULL,
    level_id INTEGER NOT NULL,
    group_id INTEGER NOT NULL,
    academic_year_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY(program_id) REFERENCES programs(id) ON DELETE CASCADE,
    FOREIGN KEY(level_id) REFERENCES levels(id) ON DELETE CASCADE,
    FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY(academic_year_id) REFERENCES academic_years(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS staff_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    matricule TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT DEFAULT '',
    department_id INTEGER,
    job_title TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY(department_id) REFERENCES departments(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    program_id INTEGER,
    level_id INTEGER,
    semester_id INTEGER,
    coeff REAL NOT NULL DEFAULT 1,
    hours_total INTEGER NOT NULL DEFAULT 0,
    hours_td INTEGER NOT NULL DEFAULT 0,
    hours_tp INTEGER NOT NULL DEFAULT 0,
    hours_cm INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(program_id) REFERENCES programs(id) ON DELETE SET NULL,
    FOREIGN KEY(level_id) REFERENCES levels(id) ON DELETE SET NULL,
    FOREIGN KEY(semester_id) REFERENCES semesters(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    capacity INTEGER NOT NULL DEFAULT 0,
    location TEXT DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS subject_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    teacher_id INTEGER NOT NULL,
    group_id INTEGER,
    semester_id INTEGER NOT NULL,
    academic_year_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
    FOREIGN KEY(teacher_id) REFERENCES teachers(id) ON DELETE CASCADE,
    FOREIGN KEY(group_id) REFERENCES groups(id) ON DELETE SET NULL,
    FOREIGN KEY(semester_id) REFERENCES semesters(id) ON DELETE CASCADE,
    FOREIGN KEY(academic_year_id) REFERENCES academic_years(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS course_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_assignment_id INTEGER NOT NULL,
    room_id INTEGER,
    session_type TEXT NOT NULL DEFAULT 'cm',
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'planned',
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(subject_assignment_id) REFERENCES subject_assignments(id) ON DELETE CASCADE,
    FOREIGN KEY(room_id) REFERENCES rooms(id) ON DELETE SET NULL,
    FOREIGN KEY(created_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS attendance_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_session_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    arrival_time TEXT DEFAULT '',
    note TEXT DEFAULT '',
    recorded_by INTEGER,
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(course_session_id) REFERENCES course_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY(recorded_by) REFERENCES users(id) ON DELETE SET NULL,
    UNIQUE(course_session_id, student_id)
);

CREATE TABLE IF NOT EXISTS absence_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attendance_record_id INTEGER NOT NULL UNIQUE,
    submitted_by INTEGER,
    reason_type TEXT NOT NULL,
    comment TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'submitted',
    submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reviewed_by INTEGER,
    reviewed_at TEXT,
    review_comment TEXT DEFAULT '',
    FOREIGN KEY(attendance_record_id) REFERENCES attendance_records(id) ON DELETE CASCADE,
    FOREIGN KEY(submitted_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY(reviewed_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_type TEXT NOT NULL,
    owner_id INTEGER NOT NULL,
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_type TEXT DEFAULT '',
    file_size INTEGER NOT NULL DEFAULT 0,
    uploaded_by INTEGER,
    uploaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(uploaded_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    type TEXT NOT NULL DEFAULT 'info',
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id INTEGER,
    before_data TEXT DEFAULT '',
    after_data TEXT DEFAULT '',
    ip_address TEXT DEFAULT '',
    user_agent TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS system_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    setting_key TEXT NOT NULL UNIQUE,
    setting_value TEXT NOT NULL,
    data_type TEXT NOT NULL DEFAULT 'string',
    description TEXT DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

PERMISSIONS = [
    ('users.create','Créer des utilisateurs','Créer des comptes'),
    ('users.update','Modifier des utilisateurs','Modifier des comptes'),
    ('users.delete','Supprimer des utilisateurs','Supprimer des comptes'),
    ('roles.manage','Gérer les rôles','Créer et affecter des rôles'),
    ('permissions.manage','Gérer les permissions','Affecter les permissions'),
    ('departments.manage','Gérer les départements','CRUD départements'),
    ('programs.manage','Gérer les filières','CRUD filières'),
    ('levels.manage','Gérer les niveaux','CRUD niveaux'),
    ('groups.manage','Gérer les groupes','CRUD groupes'),
    ('academic_years.manage','Gérer les années académiques','CRUD années'),
    ('semesters.manage','Gérer les semestres','CRUD semestres'),
    ('students.manage','Gérer les étudiants','CRUD étudiants'),
    ('teachers.manage','Gérer les enseignants','CRUD enseignants'),
    ('staff.manage','Gérer les agents','CRUD agents'),
    ('subjects.manage','Gérer les matières','CRUD matières'),
    ('rooms.manage','Gérer les salles','CRUD salles'),
    ('assignments.manage','Gérer les affectations','Affectations matières/enseignants'),
    ('sessions.manage','Gérer les séances','CRUD séances'),
    ('attendance.mark','Marquer les présences','Saisie des présences'),
    ('attendance.update','Corriger les présences','Modifier les présences'),
    ('justifications.review','Valider les justifications','Valider/refuser les justifications'),
    ('reports.view','Consulter les rapports','Accès aux rapports'),
    ('reports.export','Exporter les rapports','Export CSV'),
    ('settings.manage','Gérer les paramètres','Paramètres système'),
    ('audit.view','Voir les logs','Audit et journalisation'),
]

ROLES = [
    ('super_admin','Super Administrateur','Accès total'),
    ('admin_scolarite','Administration Scolarité','Gestion scolarité et référentiels'),
    ('chef_departement','Chef de département','Vue sur son département'),
    ('responsable_filiere','Responsable de filière','Vue sur sa filière'),
    ('enseignant','Enseignant','Saisie des présences et suivi'),
    ('agent_scolarite','Agent scolarité','Gestion opérationnelle'),
    ('etudiant','Étudiant','Consultation personnelle'),
    ('parent','Parent / Tuteur','Consultation limitée'),
]

ROLE_PERMISSION_MAP = {
    'super_admin': [p[0] for p in PERMISSIONS],
    'admin_scolarite': ['departments.manage','programs.manage','levels.manage','groups.manage','academic_years.manage','semesters.manage','students.manage','teachers.manage','staff.manage','subjects.manage','rooms.manage','assignments.manage','sessions.manage','attendance.mark','attendance.update','justifications.review','reports.view','reports.export','audit.view','settings.manage'],
    'chef_departement': ['programs.manage','levels.manage','groups.manage','teachers.manage','subjects.manage','reports.view','reports.export'],
    'responsable_filiere': ['levels.manage','groups.manage','students.manage','subjects.manage','sessions.manage','attendance.mark','attendance.update','reports.view','reports.export'],
    'enseignant': ['sessions.manage','attendance.mark','attendance.update','justifications.review','reports.view'],
    'agent_scolarite': ['students.manage','teachers.manage','attendance.mark','attendance.update','justifications.review','reports.view','reports.export'],
    'etudiant': [],
    'parent': [],
}


def reset_db(conn):
    conn.executescript(SCHEMA)
    conn.commit()


def seed(conn):
    cur = conn.cursor()
    for code, name, desc in ROLES:
        cur.execute('INSERT OR IGNORE INTO roles (code, name, description) VALUES (?, ?, ?)', (code, name, desc))
    for code, name, desc in PERMISSIONS:
        cur.execute('INSERT OR IGNORE INTO permissions (code, name, description) VALUES (?, ?, ?)', (code, name, desc))
    conn.commit()

    roles = {r['code']: r['id'] for r in conn.execute('SELECT id, code FROM roles').fetchall()}
    perms = {p['code']: p['id'] for p in conn.execute('SELECT id, code FROM permissions').fetchall()}
    for role_code, perm_codes in ROLE_PERMISSION_MAP.items():
        for perm_code in perm_codes:
            cur.execute('INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES (?, ?)', (roles[role_code], perms[perm_code]))
    conn.commit()

    cur.execute('INSERT OR IGNORE INTO departments (code, name, description) VALUES (?, ?, ?)', ('INFO', 'Informatique', 'Département informatique'))
    dept_id = cur.execute('SELECT id FROM departments WHERE code = ?', ('INFO',)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO programs (department_id, code, name, cycle, description) VALUES (?, ?, ?, ?, ?)', (dept_id, 'GL', 'Génie Logiciel', 'licence', 'Filière génie logiciel'))
    cur.execute('INSERT OR IGNORE INTO programs (department_id, code, name, cycle, description) VALUES (?, ?, ?, ?, ?)', (dept_id, 'IA', 'Intelligence Artificielle', 'master', 'Filière IA'))
    conn.commit()
    prog_ids = {r['code']: r['id'] for r in conn.execute('SELECT id, code FROM programs').fetchall()}
    cur.execute('INSERT OR IGNORE INTO academic_years (label, start_date, end_date, is_current) VALUES (?, ?, ?, 1)', ('2025-2026', '2025-09-01', '2026-07-31'))
    ay_id = cur.execute('SELECT id FROM academic_years WHERE label = ?', ('2025-2026',)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO levels (program_id, name, order_index, is_terminal) VALUES (?, ?, ?, ?)', (prog_ids['GL'], 'L1', 1, 0))
    cur.execute('INSERT OR IGNORE INTO levels (program_id, name, order_index, is_terminal) VALUES (?, ?, ?, ?)', (prog_ids['GL'], 'L2', 2, 0))
    cur.execute('INSERT OR IGNORE INTO levels (program_id, name, order_index, is_terminal) VALUES (?, ?, ?, ?)', (prog_ids['GL'], 'L3', 3, 1))
    cur.execute('INSERT OR IGNORE INTO levels (program_id, name, order_index, is_terminal) VALUES (?, ?, ?, ?)', (prog_ids['IA'], 'M1', 1, 0))
    cur.execute('INSERT OR IGNORE INTO levels (program_id, name, order_index, is_terminal) VALUES (?, ?, ?, ?)', (prog_ids['IA'], 'M2', 2, 1))
    conn.commit()
    level_ids = {(r['program_id'], r['name']): r['id'] for r in conn.execute('SELECT id, program_id, name FROM levels').fetchall()}
    cur.execute('INSERT OR IGNORE INTO semesters (academic_year_id, level_id, label, start_date, end_date, is_current) VALUES (?, ?, ?, ?, ?, 1)', (ay_id, None, 'S1', '2025-09-01', '2026-01-31'))
    cur.execute('INSERT OR IGNORE INTO semesters (academic_year_id, level_id, label, start_date, end_date, is_current) VALUES (?, ?, ?, ?, ?, 0)', (ay_id, None, 'S2', '2026-02-01', '2026-07-31'))
    sem_id = cur.execute('SELECT id FROM semesters WHERE academic_year_id = ? AND label = ? LIMIT 1', (ay_id, 'S1')).fetchone()['id']
    gl_l1 = level_ids[(prog_ids['GL'], 'L1')]
    gl_l2 = level_ids[(prog_ids['GL'], 'L2')]
    cur.execute('INSERT OR IGNORE INTO groups (level_id, academic_year_id, code, name, capacity) VALUES (?, ?, ?, ?, ?)', (gl_l1, ay_id, 'GL-L1-A', 'Génie Logiciel L1 A', 40))
    cur.execute('INSERT OR IGNORE INTO groups (level_id, academic_year_id, code, name, capacity) VALUES (?, ?, ?, ?, ?)', (gl_l2, ay_id, 'GL-L2-A', 'Génie Logiciel L2 A', 40))
    conn.commit()
    group_ids = {r['code']: r['id'] for r in conn.execute('SELECT id, code FROM groups').fetchall()}
    cur.execute('INSERT OR IGNORE INTO rooms (code, name, capacity, location) VALUES (?, ?, ?, ?)', ('A101', 'Salle A101', 60, 'Bâtiment A'))
    conn.commit()

    users = [
        ('admin', 'admin@esatic.local', 'admin', 'Admin', 'System', '00000000', 'super_admin'),
        ('scolarite', 'scolarite@esatic.local', 'scolarite', 'Agent', 'Scolarité', '01010101', 'admin_scolarite'),
        ('enseignant1', 'enseignant1@esatic.local', 'enseignant1', 'Jean', 'Doe', '02020202', 'enseignant'),
        ('etudiant1', 'etudiant1@esatic.local', 'etudiant1', 'Alice', 'Kouassi', '03030303', 'etudiant'),
    ]
    role_ids = {r['code']: r['id'] for r in conn.execute('SELECT id, code FROM roles').fetchall()}
    for username, email, password, first, last, phone, role_code in users:
        row = cur.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
        if not row:
            cur.execute('INSERT INTO users (email, username, password_hash, first_name, last_name, phone, status) VALUES (?, ?, ?, ?, ?, ?, "active")', (email, username, hash_password(password), first, last, phone))
            uid = cur.lastrowid
        else:
            uid = row['id']
        cur.execute('INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)', (uid, role_ids[role_code]))
    conn.commit()

    teacher_user = cur.execute('SELECT id FROM users WHERE username = ?', ('enseignant1',)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO teachers (user_id, matricule, first_name, last_name, email, phone, department_id, specialty) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (teacher_user, 'ENS-001', 'Jean', 'Doe', 'enseignant1@esatic.local', '02020202', dept_id, 'Développement logiciel'))
    teacher_id = cur.execute('SELECT id FROM teachers WHERE matricule = ?', ('ENS-001',)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO students (user_id, matricule, first_name, last_name, gender, birth_date, birth_place, email, phone, program_id, level_id, group_id, academic_year_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', (cur.execute('SELECT id FROM users WHERE username = ?', ('etudiant1',)).fetchone()['id'], 'ETU-001', 'Alice', 'Kouassi', 'F', '2003-01-01', 'Abidjan', 'etudiant1@esatic.local', '03030303', prog_ids['GL'], gl_l1, group_ids['GL-L1-A'], ay_id))
    conn.commit()
    student_id = cur.execute('SELECT id FROM students WHERE matricule = ?', ('ETU-001',)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO subjects (code, name, program_id, level_id, semester_id, coeff, hours_total, hours_cm) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', ('ALG-101', 'Algorithmique', prog_ids['GL'], gl_l1, sem_id, 3, 60, 30))
    subject_id = cur.execute('SELECT id FROM subjects WHERE code = ?', ('ALG-101',)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO subject_assignments (subject_id, teacher_id, group_id, semester_id, academic_year_id) VALUES (?, ?, ?, ?, ?)', (subject_id, teacher_id, group_ids['GL-L1-A'], sem_id, ay_id))
    assignment_id = cur.execute('SELECT id FROM subject_assignments WHERE subject_id = ? AND teacher_id = ?', (subject_id, teacher_id)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO course_sessions (subject_assignment_id, room_id, session_type, start_at, end_at, status, created_by) VALUES (?, ?, ?, ?, ?, "planned", ?)', (assignment_id, cur.execute('SELECT id FROM rooms WHERE code = ?', ('A101',)).fetchone()['id'], 'cm', '2026-05-01T08:00:00', '2026-05-01T10:00:00', teacher_user))
    session_id = cur.execute('SELECT id FROM course_sessions WHERE subject_assignment_id = ?', (assignment_id,)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO attendance_records (course_session_id, student_id, status, note, recorded_by) VALUES (?, ?, "absent", "Absence initiale", ?)', (session_id, student_id, teacher_user))
    attendance_id = cur.execute('SELECT id FROM attendance_records WHERE course_session_id = ? AND student_id = ?', (session_id, student_id)).fetchone()['id']
    cur.execute('INSERT OR IGNORE INTO absence_requests (attendance_record_id, submitted_by, reason_type, comment, status) VALUES (?, ?, "medical", "Certificat en attente", "submitted")', (attendance_id, teacher_user))
    cur.execute('INSERT OR IGNORE INTO system_settings (setting_key, setting_value, data_type, description) VALUES (?, ?, ?, ?)', ('absence_deadline_days', '3', 'integer', 'Nombre de jours pour justifier une absence'))
    cur.execute('INSERT OR IGNORE INTO system_settings (setting_key, setting_value, data_type, description) VALUES (?, ?, ?, ?)', ('alert_threshold', '5', 'integer', 'Seuil d’absences avant alerte'))
    conn.commit()


def main():
    conn = get_conn()
    reset_db(conn)
    seed(conn)
    conn.close()
    print(f'Base initialisée: {DB_PATH}')


if __name__ == '__main__':
    main()
