"use client";

import { useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";
const portals = [
  { role: "faculty", label: "Faculty", title: "Teaching & Learning", description: "Classes, attendance, assessments and student progress." },
  { role: "hod", label: "HOD", title: "Department Intelligence", description: "Department performance, faculty coordination and academic quality." },
  { role: "principal", label: "Principal", title: "Institution Command", description: "Campus-wide academics, operations and institutional performance." },
  { role: "chairman", label: "Chairman", title: "Strategic Oversight", description: "Institution health, governance, finance and strategic intelligence." },
] as const;
type Role = typeof portals[number]["role"];
type Access = { institution_id: string; institution_name: string; institution_slug: string; role: string };
type Dashboard = { institution_id: string; institution_name: string; role: string; scope_label: string; metrics: { key: string; label: string; value: number; description: string }[]; departments: { id: string; name: string; code: string }[]; timetable_slots: { day_of_week: number; period_number: number; starts_at: string; ends_at: string; room_name: string | null; subject_code: string; subject_name: string; section_name: string }[] };

export default function StaffPortalsPage() {
  const [role, setRole] = useState<Role>("faculty");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [access, setAccess] = useState<Access[]>([]);
  const [institutionId, setInstitutionId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [activePortal, setActivePortal] = useState(false);
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);

  const available = access.filter(item => item.role === role);
  const selected = access.find(item => item.institution_id === institutionId && item.role === role);
  const portal = portals.find(item => item.role === role)!;

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const response = await fetch(`${API}/api/v1/auth/login`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Sign-in failed.");
      const accessResponse = await fetch(`${API}/api/v1/auth/me/access`, {
        headers: { Authorization: `Bearer ${result.access_token}` }, cache: "no-store",
      });
      const accessResult = await accessResponse.json();
      if (!accessResponse.ok) throw new Error(accessResult.detail || "Unable to load your institution roles.");
      const items: Access[] = accessResult.items || [];
      setAccess(items); setToken(result.access_token);
      const matching = items.filter(item => item.role === role);
      if (!matching.length) throw new Error(`This account does not have an active ${role.toUpperCase()} membership. Ask your institution administrator to assign the correct role.`);
      setInstitutionId(matching[0].institution_id);
    } catch (err) {
      setToken(""); setAccess([]);
      setError(err instanceof Error ? err.message : "Unable to sign in.");
    } finally { setBusy(false); }
  }

  function signOut() {
    setToken(""); setPassword(""); setAccess([]); setInstitutionId(""); setActivePortal(false); setDashboard(null); setError("");
  }

  async function openWorkspace() {
    if (!selected || !token) return;
    setBusy(true); setError("");
    try {
      const response = await fetch(`${API}/api/v1/institutions/${selected.institution_id}/staff/me/dashboard`, {
        headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to load your live role dashboard.");
      setDashboard(result); setActivePortal(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load dashboard.");
    } finally { setBusy(false); }
  }

  return <main className="setup-shell">
    <header className="setup-header">
      <a className="setup-brand" href="/"><span className="setup-mark">M</span><span><strong>MEDHOS</strong><small>INSTITUTION INTELLIGENCE</small></span></a>
      <div className="setup-slogan">People | Process | AI | Campuses — A Brighter Tomorrow</div>
    </header>
    <section className="setup-hero">
      <div className="setup-eyebrow">404 ENGINEERS · ROLE-BASED ACCESS</div>
      <h1>One institution.<br /><span>Every leader in sync.</span></h1>
      <p>One secure MEDHOS identity, with access determined by verified institution memberships. Choose your workspace to continue.</p>
    </section>
    <section className="setup-card">
      {!activePortal ? <>
        <div className="portal-role-grid">
          {portals.map(item => <button type="button" key={item.role} className={role === item.role ? "portal-role-card selected" : "portal-role-card"} onClick={() => { setRole(item.role); setInstitutionId(""); setError(""); }}>
            <span className="portal-role-icon">{item.label === "Faculty" ? "✎" : item.label === "HOD" ? "⌘" : item.label === "Principal" ? "▥" : "◇"}</span>
            <strong>{item.label} Login</strong><small>{item.description}</small>
          </button>)}
        </div>
        <form className="setup-form" onSubmit={login}>
          <div><div className="setup-eyebrow">{role.toUpperCase()} WORKSPACE</div><h2>{portal.title}</h2><p>Use your existing MEDHOS account. Role access is read from your active institution membership, never from a self-selected form value.</p></div>
          <label>Work email<input type="email" autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} placeholder="name@institution.edu" /></label>
          <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} placeholder="Enter your password" /></label>
          {error && <div className="setup-alert error" role="alert">{error}</div>}
          <button className="setup-primary" disabled={busy}>{busy ? "Verifying identity & role…" : `Continue to ${portal.label} login ↗`}</button>
        </form>
      </> : null}
      {token && !activePortal && available.length > 0 && <div className="setup-form portal-institution-picker">
        <div><div className="setup-eyebrow">VERIFIED MEMBERSHIP</div><h2>Select institution</h2><p>Your account has an active {role.toUpperCase()} membership at the institution(s) below.</p></div>
        <label>Institution<select value={institutionId} onChange={e => setInstitutionId(e.target.value)}>{available.map(item => <option key={item.institution_id} value={item.institution_id}>{item.institution_name}</option>)}</select></label>
        <button type="button" className="setup-primary" disabled={!selected || busy} onClick={openWorkspace}>{busy ? "Loading role dashboard…" : `Open ${portal.label} workspace ↗`}</button>
        <button type="button" className="setup-secondary" onClick={signOut}>Sign out</button>
      </div>}
      {activePortal && selected && <div className="staff-workspace">
        <div className="staff-workspace-top"><div><div className="setup-eyebrow">{selected.institution_name.toUpperCase()}</div><h2>{portal.label} Workspace</h2><p>{portal.description}</p></div><button className="setup-secondary" onClick={signOut}>Sign out</button></div>
        <div className="staff-welcome"><span className="staff-welcome-icon">✦</span><div><strong>Welcome to MEDHOS, {portal.label}.</strong><span>Your identity and {role.toUpperCase()} access were verified against this institution's active membership.</span></div></div>
        {(role === "chairman" || role === "principal") && <div className="staff-admin-links">
          <a className="setup-secondary" href="/institution/staff">Staff invitations & access ↗</a>
          <a className="setup-secondary" href="/institution/academic-staff">Faculty & HOD management ↗</a>
          <a className="setup-secondary" href="/institution/setup">Academic structure setup ↗</a>
        </div>}
        {dashboard && <>
          <div className="staff-dashboard-heading"><div><div className="setup-eyebrow">LIVE INSTITUTION DATA</div><h3>{dashboard.scope_label}</h3><p>Metrics are retrieved from MEDHOS academic records and scoped to your verified role.</p></div><button className="setup-secondary" onClick={openWorkspace} disabled={busy}>Refresh ↻</button></div>
          <div className="staff-module-grid">
            {dashboard.metrics.map((metric,index)=><article className="staff-module staff-metric" key={metric.key}><span>0{index+1}</span><strong>{metric.value.toLocaleString("en-IN")}</strong><b>{metric.label}</b><small>{metric.description}</small></article>)}
          </div>
          {dashboard.timetable_slots.length>0 && <section className="staff-department-list"><div className="setup-eyebrow">FACULTY WEEKLY SCHEDULE</div><h3>My scheduled classes</h3><div className="staff-timetable-list">{dashboard.timetable_slots.map((slot,index)=><article key={`${slot.day_of_week}-${slot.period_number}-${index}`}><div><strong>{["","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"][slot.day_of_week]} · Period {slot.period_number}</strong><span>{slot.subject_code} · {slot.subject_name} · {slot.section_name}</span></div><small>{slot.starts_at.slice(0,5)}–{slot.ends_at.slice(0,5)} · {slot.room_name||"Room TBA"}</small></article>)}</div></section>}
          {dashboard.departments.length>0 && <section className="staff-department-list"><div className="setup-eyebrow">{role==="hod"?"YOUR LEADERSHIP SCOPE":"ACADEMIC STRUCTURE"}</div><h3>Departments</h3><div className="staff-department-grid">{dashboard.departments.map(department=><article key={department.id}><strong>{department.name}</strong><span>{department.code}</span></article>)}</div></section>}
          <div className="setup-alert">Live summary only: detailed attendance workflows, assessment analytics, approvals, finance intelligence and JARVIS actions are separate upcoming modules.</div>
        </>}
      </div>}
    </section>
    <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
  </main>;
}
