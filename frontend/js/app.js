const api = {
  async req(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      credentials: "same-origin",
      ...options
    });
    const text = await res.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch { data = { raw: text }; }
    if (!res.ok) throw new Error(data?.error || "Erreur API");
    return data;
  },
  get: (u) => api.req(u),
  post: (u, b) => api.req(u, { method: "POST", body: JSON.stringify(b) }),
  put: (u, b) => api.req(u, { method: "PUT", body: JSON.stringify(b) }),
  del: (u) => api.req(u, { method: "DELETE" }),
};

const state = { me: null, active: "dashboard" };
const app = document.getElementById("app");

const entities = [
  ["departments", "Départements", "departments.manage"],
  ["programs", "Filières", "programs.manage"],
  ["levels", "Niveaux", "levels.manage"],
  ["academic_years", "Années académiques", "academic_years.manage"],
  ["semesters", "Semestres", "semesters.manage"],
  ["groups", "Groupes", "groups.manage"],
  ["teachers", "Enseignants", "teachers.manage"],
  ["students", "Étudiants", "students.manage"],
  ["staff_members", "Agents", "staff.manage"],
  ["subjects", "Matières", "subjects.manage"],
  ["rooms", "Salles", "rooms.manage"],
  ["subject_assignments", "Affectations", "assignments.manage"],
  ["course_sessions", "Séances", "sessions.manage"],
  ["attendance_records", "Présences", "attendance.mark"],
  ["absence_requests", "Justifications", "justifications.review"],
  ["system_settings", "Paramètres", "settings.manage"],
];

function toast(message) {
  let el = document.querySelector(".toast");
  if (!el) {
    el = document.createElement("div");
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = message;
  clearTimeout(el._t);
  el._t = setTimeout(() => el.remove(), 2600);
}

function can(perm) {
  if (!state.me) return false;
  if (state.me.roles?.includes("super_admin")) return true;
  if (!perm) return true;
  return (state.me.permissions || []).includes(perm);
}

function fmt(v) {
  if (v === null || v === undefined || v === "") return "—";
  return String(v);
}

function menuBtn(key, label) {
  return `<button class="${state.active===key?"active":""}" onclick="setActive('${key}')"><span>${label}</span><span>›</span></button>`;
}

function nav() {
  return `
    <div class="sidebar">
      <div class="brand">
        <div>
          <h2>ESATIC ABSENCES</h2>
          <div class="small">Back-office académique</div>
        </div>
        <button class="btn btn-ghost" onclick="logout()">Sortir</button>
      </div>
      <div class="nav">
        ${menuBtn("dashboard", "Tableau de bord")}
        ${can("users.create") ? menuBtn("admin", "Administration") : ""}
        ${can("programs.manage") ? menuBtn("academics", "Structure académique") : ""}
        ${can("students.manage") || can("teachers.manage") ? menuBtn("people", "Personnes") : ""}
        ${can("subjects.manage") ? menuBtn("pedagogy", "Pédagogie") : ""}
        ${can("attendance.mark") ? menuBtn("attendance", "Présences") : ""}
        ${can("justifications.review") ? menuBtn("justifications", "Justifications") : ""}
        ${can("reports.view") ? menuBtn("reports", "Rapports") : ""}
        ${can("settings.manage") ? menuBtn("settings", "Paramètres") : ""}
        ${can("audit.view") ? menuBtn("audit", "Journal d’audit") : ""}
      </div>
      <div style="margin-top:18px" class="card panel">
        <div class="small">Connecté</div>
        <div style="font-weight:700">${state.me?.first_name || ""} ${state.me?.last_name || ""}</div>
        <div class="small">${(state.me?.roles || []).join(", ")}</div>
      </div>
    </div>`;
}

function shell(content) {
  app.innerHTML = `
    <div class="layout">
      ${nav()}
      <div class="main">
        <div class="topbar">
          <div>
            <div class="badge">Système de gestion des absences</div>
            <h1 style="margin:10px 0 4px">${titleFor(state.active)}</h1>
            <div class="muted">Module prêt à être étendu pour la production.</div>
          </div>
          <div class="row">
            <button class="btn btn-ghost" onclick="refresh()">Rafraîchir</button>
            <button class="btn btn-primary" onclick="setActive('dashboard')">Accueil</button>
          </div>
        </div>
        ${content}
      </div>
    </div>`;
}

function titleFor(key) {
  return ({dashboard:"Tableau de bord", admin:"Administration", academics:"Structure académique", people:"Personnes", pedagogy:"Pédagogie", attendance:"Présences", justifications:"Justifications", reports:"Rapports", settings:"Paramètres", audit:"Journal d’audit"})[key] || "Module";
}

function loginView() {
  app.innerHTML = `
    <div class="login-wrap">
      <div class="card login-card">
        <div class="login-hero">
          <div class="badge">ESATIC • Version complète</div>
          <div class="h1">Gestion des absences, des justifications et des accès.</div>
          <p class="p">Une base solide pour gérer la scolarité, les filières, les niveaux, les groupes, les séances, les présences et l’administration.</p>
          <ul class="p" style="padding-left:18px;line-height:1.9">
            <li>RBAC complet</li>
            <li>Structure académique normalisée</li>
            <li>Journal d’audit</li>
            <li>Interface admin</li>
          </ul>
        </div>
        <div class="login-form">
          <h2>Connexion</h2>
          <p class="muted">Utilise les comptes de test fournis dans le README.</p>
          <form id="loginForm">
            <div class="field"><label>Nom d’utilisateur</label><input name="username" autocomplete="username" required></div>
            <div class="field"><label>Mot de passe</label><input type="password" name="password" autocomplete="current-password" required></div>
            <button class="btn btn-primary" type="submit" style="width:100%">Se connecter</button>
          </form>
        </div>
      </div>
    </div>`;
  document.getElementById("loginForm").onsubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const data = await api.post("/api/auth/login", { username: fd.get("username"), password: fd.get("password") });
      state.me = data.user;
      state.active = "dashboard";
      toast("Connexion réussie");
      render();
    } catch (err) { toast(err.message); }
  };
}

async function loadMe() {
  const data = await api.get("/api/auth/me");
  state.me = data.user;
}

async function logout() {
  try { await api.post("/api/auth/logout", {}); } catch {}
  state.me = null;
  state.active = "dashboard";
  render();
}

function setActive(key) {
  state.active = key;
  render();
}

function refresh() {
  render(true);
}

async function render() {
  if (!state.me) {
    loginView();
    return;
  }
  const content = await contentFor(state.active);
  shell(content);
}

async function contentFor(key) {
  if (key === "dashboard") return dashboard();
  if (key === "admin") return entityModule("users", "Gestion des utilisateurs et des rôles");
  if (key === "academics") return entityHub(["departments","programs","levels","academic_years","semesters","groups"]);
  if (key === "people") return entityHub(["teachers","students","staff_members"]);
  if (key === "pedagogy") return entityHub(["subjects","rooms","subject_assignments","course_sessions"]);
  if (key === "attendance") return entityHub(["attendance_records"]);
  if (key === "justifications") return entityHub(["absence_requests"]);
  if (key === "reports") return reportsView();
  if (key === "settings") return entityModule("system_settings", "Paramètres système");
  if (key === "audit") return auditView();
  return dashboard();
}

function entityHub(list) {
  return `
    <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(250px,1fr));">
      ${list.map(k => {
        const meta = entities.find(e => e[0] === k);
        if (!meta || !can(meta[2])) return "";
        return `<div class="card panel">
          <div class="badge">${meta[1]}</div>
          <div style="margin-top:10px;font-size:26px;font-weight:800">${meta[1]}</div>
          <div class="muted">Consultation et gestion complète</div>
          <div style="margin-top:14px"><button class="btn btn-primary" onclick="openEntity('${k}')">Ouvrir</button></div>
        </div>`;
      }).join("")}
    </div>`;
}

async function dashboard() {
  const stats = await api.get("/api/dashboard/stats");
  const recent = await api.get("/api/dashboard/recent-absences");
  const pending = await api.get("/api/dashboard/pending-justifications");
  return `
    <div class="grid stats">
      ${kpi("Utilisateurs", stats.users)}
      ${kpi("Étudiants", stats.students)}
      ${kpi("Présences saisies", stats.attendance_records)}
      ${kpi("Absences", stats.absent_records)}
    </div>
    <div class="grid" style="grid-template-columns:1.2fr .8fr;margin-top:16px">
      <div class="card panel">
        <div class="row" style="justify-content:space-between;align-items:center">
          <div><h3 style="margin:0">Absences récentes</h3><div class="small">Dernières saisies</div></div>
        </div>
        <div class="table-wrap" style="margin-top:12px">
          <table>
            <thead><tr><th>Étudiant</th><th>Matière</th><th>Statut</th><th>Date</th></tr></thead>
            <tbody>${recent.map(r => `<tr><td>${r.student_first_name} ${r.student_last_name}<div class="small">${r.student_matricule}</div></td><td>${r.subject_name}</td><td><span class="kpi">${r.status}</span></td><td>${fmt(r.recorded_at)}</td></tr>`).join("") || "<tr><td colspan='4'>Aucune donnée</td></tr>"}</tbody>
          </table>
        </div>
      </div>
      <div class="card panel">
        <h3 style="margin-top:0">Justifications à traiter</h3>
        <div class="small">En attente de revue</div>
        <div style="margin-top:12px;display:grid;gap:10px">
          ${pending.slice(0,6).map(j => `<div class="card" style="padding:12px;background:#0b1220"><div><strong>${j.student_first_name} ${j.student_last_name}</strong></div><div class="small">${j.reason_type} • ${j.status}</div></div>`).join("") || "<div class='muted'>Aucune justification</div>"}
        </div>
      </div>
    </div>`;
}

function kpi(label, value) {
  return `<div class="card panel stat"><div class="small">${label}</div><div class="num">${value ?? 0}</div></div>`;
}

function entityFields(entity) {
  const schemas = {
    departments: ["code","name","description","is_active"],
    programs: ["department_id","code","name","cycle","description","is_active"],
    levels: ["program_id","name","order_index","is_terminal","is_active"],
    academic_years: ["label","start_date","end_date","is_current"],
    semesters: ["academic_year_id","level_id","label","start_date","end_date","is_current"],
    groups: ["level_id","academic_year_id","code","name","capacity","is_active"],
    teachers: ["user_id","matricule","first_name","last_name","email","phone","department_id","specialty","status"],
    students: ["user_id","matricule","first_name","last_name","gender","birth_date","birth_place","email","phone","photo_url","program_id","level_id","group_id","academic_year_id","status"],
    staff_members: ["user_id","matricule","first_name","last_name","email","phone","department_id","job_title","status"],
    subjects: ["code","name","program_id","level_id","semester_id","coeff","hours_total","hours_td","hours_tp","hours_cm","is_active"],
    rooms: ["code","name","capacity","location","is_active"],
    subject_assignments: ["subject_id","teacher_id","group_id","semester_id","academic_year_id","status"],
    course_sessions: ["subject_assignment_id","room_id","session_type","start_at","end_at","status","created_by"],
    attendance_records: ["course_session_id","student_id","status","arrival_time","note","recorded_by"],
    absence_requests: ["attendance_record_id","submitted_by","reason_type","comment","status","reviewed_by","review_comment"],
    system_settings: ["setting_key","setting_value","data_type","description"],
    users: ["email","username","password","first_name","last_name","phone","status","roles"],
  };
  return schemas[entity] || ["name"];
}

function renderInput(field) {
  if (["is_active","is_current","is_terminal"].includes(field)) {
    return `<select name="${field}"><option value="1">Oui</option><option value="0">Non</option></select>`;
  }
  if (field === "roles") return `<input name="roles" placeholder="super_admin,admin_scolarite">`;
  if (field === "status") return `<select name="status"><option value="active">active</option><option value="inactive">inactive</option><option value="locked">locked</option><option value="planned">planned</option><option value="ongoing">ongoing</option><option value="closed">closed</option><option value="cancelled">cancelled</option><option value="submitted">submitted</option><option value="under_review">under_review</option><option value="approved">approved</option><option value="rejected">rejected</option><option value="present">present</option><option value="absent">absent</option><option value="late">late</option><option value="excused">excused</option><option value="dispensed">dispensed</option></select>`;
  if (field.endsWith("_id")) return `<input type="number" name="${field}" placeholder="ID">`;
  if (["start_date","end_date","birth_date","start_at","end_at","reviewed_at"].includes(field)) return `<input type="text" name="${field}" placeholder="YYYY-MM-DD ou ISO">`;
  if (field === "coeff") return `<input type="number" step="0.1" name="${field}">`;
  if (["hours_total","hours_td","hours_tp","hours_cm","capacity","order_index"].includes(field)) return `<input type="number" name="${field}">`;
  if (field === "password") return `<input type="password" name="${field}">`;
  return `<input name="${field}">`;
}

function renderRows(entity, items) {
  if (!items?.length) return `<tr><td colspan="999">Aucune donnée</td></tr>`;
  const fields = entityFields(entity);
  return items.map(item => `<tr>
    ${fields.map(f => `<td>${fmt(item[f])}</td>`).join("")}
    <td>
      <button class="btn btn-ghost" onclick="editEntity('${entity}', ${item.id})">Éditer</button>
      <button class="btn btn-ghost" onclick="deleteEntity('${entity}', ${item.id})">Supprimer</button>
    </td>
  </tr>`).join("");
}

async function openEntity(entity) {
  state.active = null;
  const content = await entityModule(entity);
  shell(content);
  bindEntityForm(entity);
}

async function entityModule(entity, description = "") {
  if (!can(entities.find(e => e[0]===entity)?.[2])) return `<div class="card panel">Accès refusé</div>`;
  const items = await api.get(`/api/${entity}`);
  const fields = entityFields(entity);
  const meta = entities.find(e => e[0] === entity);
  return `
    <div class="card panel">
      <div class="row" style="justify-content:space-between;align-items:end">
        <div><h3 style="margin:0">${meta?.[1] || entity}</h3><div class="small">${description || "Gestion complète"}</div></div>
      </div>
      <form id="form-${entity}" class="grid" style="grid-template-columns:repeat(auto-fit,minmax(220px,1fr));margin-top:14px">
        ${fields.map(f => `<div class="field"><label>${f}</label>${renderInput(f)}</div>`).join("")}
        <div style="display:flex;align-items:end"><button class="btn btn-primary" type="submit">Enregistrer</button></div>
      </form>
    </div>
    <div class="card panel" style="margin-top:16px">
      <div class="row" style="justify-content:space-between;align-items:center">
        <h3 style="margin:0">Liste</h3>
        <input id="search-${entity}" placeholder="Rechercher..." style="max-width:280px" class="field" />
      </div>
      <div class="table-wrap" style="margin-top:12px">
        <table>
          <thead><tr>${fields.map(f => `<th>${f}</th>`).join("")}<th>Actions</th></tr></thead>
          <tbody id="tbody-${entity}">${renderRows(entity, items)}</tbody>
        </table>
      </div>
    </div>`;
}

function bindEntityForm(entity) {
  const form = document.getElementById(`form-${entity}`);
  const search = document.getElementById(`search-${entity}`);
  if (search) search.oninput = async () => {
    const items = await api.get(`/api/${entity}?search=${encodeURIComponent(search.value)}`);
    document.getElementById(`tbody-${entity}`).innerHTML = renderRows(entity, items);
  };
  if (!form) return;
  form.onsubmit = async (e) => {
    e.preventDefault();
    const payload = Object.fromEntries(new FormData(form).entries());
    try {
      await api.post(`/api/${entity}`, payload);
      toast("Enregistré");
      openEntity(entity);
    } catch (err) { toast(err.message); }
  };
}

async function editEntity(entity, id) {
  const rows = await api.get(`/api/${entity}`);
  const item = rows.find(x => Number(x.id) === Number(id));
  if (!item) return;
  const payload = prompt(`Modification ${entity}\nColle un JSON valide`, JSON.stringify(item, null, 2));
  if (!payload) return;
  try {
    await api.put(`/api/${entity}/${id}`, JSON.parse(payload));
    toast("Modifié");
    openEntity(entity);
  } catch (err) { toast(err.message); }
}

async function deleteEntity(entity, id) {
  if (!confirm("Supprimer cet élément ?")) return;
  try {
    await api.del(`/api/${entity}/${id}`);
    toast("Supprimé");
    openEntity(entity);
  } catch (err) { toast(err.message); }
}

async function reportsView() {
  const data = await api.get("/api/reports/attendance-summary");
  return `<div class="card panel"><h3 style="margin-top:0">Rapport synthétique des absences</h3>
    <div class="table-wrap"><table>
      <thead><tr><th>Filière</th><th>Total</th><th>Présents</th><th>Absents</th><th>Retards</th></tr></thead>
      <tbody>${data.map(r => `<tr><td>${r.program_name}</td><td>${r.total_records}</td><td>${r.present_count || 0}</td><td>${r.absent_count || 0}</td><td>${r.late_count || 0}</td></tr>`).join("") || "<tr><td colspan='5'>Aucune donnée</td></tr>"}</tbody>
    </table></div></div>`;
}

async function auditView() {
  const logs = await api.get("/api/audit-logs");
  return `<div class="card panel"><h3 style="margin-top:0">Audit logs</h3>
    <div class="table-wrap"><table>
      <thead><tr><th>Date</th><th>Action</th><th>Entité</th><th>Utilisateur</th><th>IP</th></tr></thead>
      <tbody>${logs.map(l => `<tr><td>${l.created_at}</td><td>${l.action}</td><td>${l.entity_type}</td><td>${l.user_id || "—"}</td><td>${l.ip_address || "—"}</td></tr>`).join("") || "<tr><td colspan='5'>Aucun log</td></tr>"}</tbody>
    </table></div></div>`;
}

window.setActive = setActive;
window.logout = logout;
window.refresh = refresh;
window.openEntity = openEntity;
window.editEntity = editEntity;
window.deleteEntity = deleteEntity;
window.render = render;

(async function boot(){
  try { await loadMe(); } catch {}
  render();
})();
