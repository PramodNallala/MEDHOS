"use client";

import { useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";
type Program = { id: string; name: string; code: string; duration_years: number };
type AcademicYear = { id: string; name: string };
type Section = { id: string; name: string; capacity: number | null; semester_id: string };

export default function StudentEnrollmentPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [institutionId, setInstitutionId] = useState("");
  const [programs, setPrograms] = useState<Program[]>([]);
  const [years, setYears] = useState<AcademicYear[]>([]);
  const [sections, setSections] = useState<Section[]>([]);
  const [programId, setProgramId] = useState("");
  const [yearId, setYearId] = useState("");
  const [sectionId, setSectionId] = useState("");
  const [rows, setRows] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [created, setCreated] = useState(0);

  async function api(path: string, method = "GET", body?: unknown) {
    const response = await fetch(`${API}/api/v1/institutions/${institutionId}/${path}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "Request failed.");
    return data;
  }

  async function connect(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const login = await fetch(`${API}/api/v1/auth/login`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const auth = await login.json();
      if (!login.ok) throw new Error(auth.detail || "Sign-in failed.");
      setToken(auth.access_token);
      const [p, y, s] = await Promise.all([
        fetch(`${API}/api/v1/institutions/${institutionId}/academic-structure/programs`, { headers: { Authorization: `Bearer ${auth.access_token}` } }),
        fetch(`${API}/api/v1/institutions/${institutionId}/academic-structure/academic-years`, { headers: { Authorization: `Bearer ${auth.access_token}` } }),
        fetch(`${API}/api/v1/institutions/${institutionId}/academic-structure/sections`, { headers: { Authorization: `Bearer ${auth.access_token}` } }),
      ]);
      const [pd, yd, sd] = await Promise.all([p.json(), y.json(), s.json()]);
      if (!p.ok) throw new Error(pd.detail || "Unable to load programs.");
      if (!y.ok) throw new Error(yd.detail || "Unable to load academic years.");
      if (!s.ok) throw new Error(sd.detail || "Unable to load sections.");
      setPrograms(pd); setYears(yd); setSections(sd);
      setNotice("Institution access verified. Choose the academic destination for this student batch.");
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to connect."); }
    finally { setBusy(false); }
  }

  async function enroll(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice(""); setCreated(0);
    try {
      const students = rows.split(/\r?\n/).map(line => line.trim()).filter(Boolean).map((line, index) => {
        const [studentEmail, studentNumber] = line.split(",").map(value => value.trim());
        if (!studentEmail || !studentNumber) throw new Error(`Line ${index + 1}: use email,student_number`);
        return { email: studentEmail, student_number: studentNumber, program_id: programId, academic_year_id: yearId, section_id: sectionId || null };
      });
      if (!students.length) throw new Error("Add at least one student row.");
      if (students.length > 500) throw new Error("Upload a maximum of 500 students per batch.");
      const result = await api("students/enroll", "POST", { students });
      setCreated(result.created_count);
      setNotice(`${result.created_count} student(s) enrolled successfully.`);
      setRows("");
    } catch (err) { setError(err instanceof Error ? err.message : "Enrollment failed."); }
    finally { setBusy(false); }
  }

  return <main className="setup-shell">
    <header className="setup-header">
      <a className="setup-brand" href="/"><span className="setup-mark">M</span><span><strong>MEDHOS</strong><small>STUDENT IDENTITY INTELLIGENCE</small></span></a>
      <div className="setup-slogan">People | Process | AI | Campuses — A Brighter Tomorrow</div>
    </header>
    <section className="setup-hero">
      <div className="setup-eyebrow">404 ENGINEERS · STUDENT ENROLLMENT</div>
      <h1>Bring every learner<br /><span>into your campus.</span></h1>
      <p>Enroll existing MEDHOS accounts into an approved institution, assign academic destinations and preserve a single global student identity.</p>
    </section>
    <section className="setup-card">
      {error && <div className="setup-alert error" role="alert">{error}</div>}
      {notice && <div className="setup-alert" role="status">{notice}</div>}
      {!token ? <form className="setup-form" onSubmit={connect}>
        <div><div className="setup-eyebrow">SECURE ADMIN ACCESS</div><h2>Connect your institution</h2><p>Sign in with an active institution administrator, chairman or principal account.</p></div>
        <label>Institution ID<input required value={institutionId} onChange={e => setInstitutionId(e.target.value.trim())} placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" /></label>
        <label>Administrator email<input type="email" required value={email} onChange={e => setEmail(e.target.value)} autoComplete="username" /></label>
        <label>Password<input type="password" required value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" /></label>
        <button className="setup-primary" disabled={busy}>{busy ? "Verifying access…" : "Load enrollment workspace ↗"}</button>
      </form> : <form className="setup-form" onSubmit={enroll}>
        <div><div className="setup-eyebrow">BULK ENROLLMENT · MAX 500 PER BATCH</div><h2>Assign academic destination</h2><p>Each learner must already have a MEDHOS account. This process never creates or resets passwords.</p></div>
        <label>Program<select required value={programId} onChange={e => setProgramId(e.target.value)}><option value="">Choose program</option>{programs.map(p => <option key={p.id} value={p.id}>{p.code} · {p.name}</option>)}</select></label>
        <label>Academic year<select required value={yearId} onChange={e => setYearId(e.target.value)}><option value="">Choose academic year</option>{years.map(y => <option key={y.id} value={y.id}>{y.name}</option>)}</select></label>
        <label>Section (optional)<select value={sectionId} onChange={e => setSectionId(e.target.value)}><option value="">No section assignment</option>{sections.map(s => <option key={s.id} value={s.id}>{s.name}{s.capacity ? ` · Capacity ${s.capacity}` : ""}</option>)}</select></label>
        <label>Student list <span className="setup-hint">One student per line: email,student_number</span><textarea required rows={9} value={rows} onChange={e => setRows(e.target.value)} placeholder={"student1@example.com,CSE-001\nstudent2@example.com,CSE-002"} /></label>
        <div className="setup-hint">Example: pramod@example.com,CSE-001. Duplicate emails, roll numbers, unknown accounts, cross-institution records and full sections are rejected.</div>
        <button className="setup-primary" disabled={busy || !programId || !yearId || !rows.trim()}>{busy ? "Enrolling students…" : "Validate & enroll students ↗"}</button>
        {created > 0 && <div className="setup-complete"><strong>{created} learners enrolled</strong><span>Institution membership and academic enrollment were created together.</span></div>}
        <button type="button" className="setup-secondary" onClick={() => { setToken(""); setPassword(""); setNotice(""); }}>Sign out</button>
      </form>}
    </section>
    <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
  </main>;
}
