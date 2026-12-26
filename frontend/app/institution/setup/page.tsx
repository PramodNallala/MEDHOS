"use client";

import { useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";
type Department = { id: string; name: string; code: string };
type Program = { id: string; name: string; code: string; duration_years: number };
type AcademicYear = { id: string; name: string };
type Semester = { id: string; name: string; number: number };

const steps = ["Secure access", "Departments", "Programs", "Academic years", "Semesters", "Sections"];

export default function InstitutionSetupPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [institutionId, setInstitutionId] = useState("");
  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [departments, setDepartments] = useState<Department[]>([]);
  const [programs, setPrograms] = useState<Program[]>([]);
  const [years, setYears] = useState<AcademicYear[]>([]);
  const [semesters, setSemesters] = useState<Semester[]>([]);
  const [departmentName, setDepartmentName] = useState("");
  const [departmentCode, setDepartmentCode] = useState("");
  const [programName, setProgramName] = useState("");
  const [programCode, setProgramCode] = useState("");
  const [duration, setDuration] = useState("4");
  const [departmentId, setDepartmentId] = useState("");
  const [yearName, setYearName] = useState("2026-27");
  const [yearStart, setYearStart] = useState("2026-07-01");
  const [yearEnd, setYearEnd] = useState("2027-06-30");
  const [semesterNumber, setSemesterNumber] = useState("1");
  const [semesterName, setSemesterName] = useState("Semester 1");
  const [programId, setProgramId] = useState("");
  const [yearId, setYearId] = useState("");
  const [sectionName, setSectionName] = useState("A");
  const [sectionCapacity, setSectionCapacity] = useState("60");
  const [semesterId, setSemesterId] = useState("");

  async function request(path: string, method = "POST", body?: unknown) {
    const response = await fetch(`${API}/api/v1/institutions/${institutionId}/academic-structure/${path}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || "The request could not be completed.");
    return payload;
  }

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API}/api/v1/auth/login`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Sign-in failed.");
      setToken(payload.access_token); setStep(1);
      setNotice("Signed in. Enter the approved institution ID to load its academic setup.");
    } catch (err) { setError(err instanceof Error ? err.message : "Sign-in failed."); }
    finally { setBusy(false); }
  }

  async function loadStructure(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const [d, p, y, s] = await Promise.all([
        request("departments", "GET"), request("programs", "GET"),
        request("academic-years", "GET"), request("semesters", "GET"),
      ]);
      setDepartments(d); setPrograms(p); setYears(y); setSemesters(s);
      setStep(1); setNotice("Institution verified. Your current academic structure is loaded.");
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to load structure."); }
    finally { setBusy(false); }
  }

  async function submit(event: FormEvent<HTMLFormElement>, path: string, body: unknown, after: () => void, success: string) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try { await request(path, "POST", body); after(); setNotice(success); }
    catch (err) { setError(err instanceof Error ? err.message : "Unable to save this item."); }
    finally { setBusy(false); }
  }

  return (
    <main className="setup-shell">
      <header className="setup-header">
        <a className="setup-brand" href="/"><span className="setup-mark">M</span><span><strong>MEDHOS</strong><small>INSTITUTION INTELLIGENCE</small></span></a>
        <div className="setup-slogan">People | Process | AI | Campuses — A Brighter Tomorrow</div>
      </header>
      <section className="setup-hero">
        <div className="setup-eyebrow">404 ENGINEERS · INSTITUTION ONBOARDING</div>
        <h1>Build your campus<br /><span>structure, intelligently.</span></h1>
        <p>Configure your institution's academic foundation in a guided, secure workspace. Every record remains scoped to your approved institution.</p>
      </section>
      <section className="setup-card">
        <div className="setup-progress">
          {steps.map((label, index) => <div className={index <= step ? "setup-step active" : "setup-step"} key={label}><span>{index + 1}</span><small>{label}</small></div>)}
        </div>
        {error && <div className="setup-alert error" role="alert">{error}</div>}
        {notice && <div className="setup-alert" role="status">{notice}</div>}
        {step === 0 && <form className="setup-form" onSubmit={signIn}>
          <div><div className="setup-eyebrow">STEP 1 · AUTHENTICATION</div><h2>Sign in as an institution administrator</h2><p>Use the account that was approved as an institution administrator, chairman or principal.</p></div>
          <label>Email address<input type="email" required value={email} onChange={e => setEmail(e.target.value)} autoComplete="username" /></label>
          <label>Password<input type="password" required value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" /></label>
          <button className="setup-primary" disabled={busy}>{busy ? "Signing in…" : "Continue securely"} <span>↗</span></button>
        </form>}
        {step === 1 && <form className="setup-form" onSubmit={loadStructure}>
          <div><div className="setup-eyebrow">STEP 2 · INSTITUTION</div><h2>Connect your approved institution</h2><p>Enter the institution ID supplied by your MEDHOS platform administrator. Pending institutions cannot configure academic records.</p></div>
          <label>Institution ID<input required value={institutionId} onChange={e => setInstitutionId(e.target.value.trim())} placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx" /></label>
          <button className="setup-primary" disabled={busy || !institutionId}>{busy ? "Verifying access…" : "Load academic structure"} <span>↗</span></button>
        </form>}
        {step === 2 && <form className="setup-form" onSubmit={e => submit(e, "departments", { name: departmentName, code: departmentCode }, async () => { const rows = await request("departments", "GET"); setDepartments(rows); setDepartmentName(""); setDepartmentCode(""); }, "Department saved.")}>
          <div><div className="setup-eyebrow">STEP 3 · DEPARTMENTS</div><h2>Create departments</h2><p>Add the academic departments that operate within your institution.</p></div>
          <label>Department name<input required minLength={2} value={departmentName} onChange={e => setDepartmentName(e.target.value)} placeholder="Computer Science and Engineering" /></label>
          <label>Department code<input required value={departmentCode} onChange={e => setDepartmentCode(e.target.value.toUpperCase())} placeholder="CSE" /></label>
          <button className="setup-primary" disabled={busy}>{busy ? "Saving…" : "Save department"}</button>
          <div className="setup-existing"><strong>Saved departments</strong>{departments.length ? departments.map(d => <span key={d.id}>{d.code} · {d.name}</span>) : <small>No departments yet.</small>}</div>
          <button type="button" className="setup-secondary" onClick={() => setStep(3)}>Continue to programs →</button>
        </form>}
        {step === 3 && <form className="setup-form" onSubmit={e => submit(e, "programs", { department_id: departmentId, name: programName, code: programCode, duration_years: Number(duration) }, async () => { const rows = await request("programs", "GET"); setPrograms(rows); setProgramName(""); setProgramCode(""); }, "Program saved.")}>
          <div><div className="setup-eyebrow">STEP 4 · PROGRAMS</div><h2>Define academic programs</h2><p>Each program must belong to a department in this institution.</p></div>
          <label>Department<select required value={departmentId} onChange={e => setDepartmentId(e.target.value)}><option value="">Select department</option>{departments.map(d => <option key={d.id} value={d.id}>{d.code} · {d.name}</option>)}</select></label>
          <label>Program name<input required value={programName} onChange={e => setProgramName(e.target.value)} placeholder="B.Tech Computer Science and Engineering" /></label>
          <label>Program code<input required value={programCode} onChange={e => setProgramCode(e.target.value.toUpperCase())} placeholder="BTECH-CSE" /></label>
          <label>Duration<select value={duration} onChange={e => setDuration(e.target.value)}>{[1,2,3,4,5,6].map(n => <option key={n} value={n}>{n} years</option>)}</select></label>
          <button className="setup-primary" disabled={busy || !departmentId}>{busy ? "Saving…" : "Save program"}</button>
          <div className="setup-existing"><strong>Saved programs</strong>{programs.map(p => <span key={p.id}>{p.code} · {p.name} ({p.duration_years} years)</span>)}</div>
          <button type="button" className="setup-secondary" onClick={() => setStep(4)}>Continue to academic years →</button>
        </form>}
        {step === 4 && <form className="setup-form" onSubmit={e => submit(e, "academic-years", { name: yearName, starts_on: yearStart, ends_on: yearEnd }, async () => { const rows = await request("academic-years", "GET"); setYears(rows); }, "Academic year saved.")}>
          <div><div className="setup-eyebrow">STEP 5 · ACADEMIC YEARS</div><h2>Set your academic calendar</h2><p>Academic year dates are institution-specific. You can add more than one year.</p></div>
          <label>Academic year name<input required value={yearName} onChange={e => setYearName(e.target.value)} /></label>
          <div className="setup-two"><label>Starts on<input type="date" required value={yearStart} onChange={e => setYearStart(e.target.value)} /></label><label>Ends on<input type="date" required value={yearEnd} onChange={e => setYearEnd(e.target.value)} /></label></div>
          <button className="setup-primary" disabled={busy}>{busy ? "Saving…" : "Save academic year"}</button>
          <div className="setup-existing"><strong>Saved academic years</strong>{years.map(y => <span key={y.id}>{y.name}</span>)}</div>
          <button type="button" className="setup-secondary" onClick={() => setStep(5)}>Continue to semesters →</button>
        </form>}
        {step === 5 && <form className="setup-form" onSubmit={e => submit(e, "semesters", { program_id: programId, academic_year_id: yearId, number: Number(semesterNumber), name: semesterName }, async () => { const rows = await request("semesters", "GET"); setSemesters(rows); }, "Semester saved.")}>
          <div><div className="setup-eyebrow">STEP 6 · SEMESTERS</div><h2>Configure semesters</h2><p>Link each semester to a program and academic year.</p></div>
          <label>Program<select required value={programId} onChange={e => setProgramId(e.target.value)}><option value="">Select program</option>{programs.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
          <label>Academic year<select required value={yearId} onChange={e => setYearId(e.target.value)}><option value="">Select academic year</option>{years.map(y => <option key={y.id} value={y.id}>{y.name}</option>)}</select></label>
          <label>Semester number<input type="number" min="1" max="20" required value={semesterNumber} onChange={e => setSemesterNumber(e.target.value)} /></label>
          <label>Semester name<input required value={semesterName} onChange={e => setSemesterName(e.target.value)} /></label>
          <button className="setup-primary" disabled={busy || !programId || !yearId}>{busy ? "Saving…" : "Save semester"}</button>
          <div className="setup-existing"><strong>Saved semesters</strong>{semesters.map(s => <span key={s.id}>{s.name} · #{s.number}</span>)}</div>
          <button type="button" className="setup-secondary" onClick={() => setStep(6)}>Continue to sections →</button>
        </form>}
        {step === 6 && <form className="setup-form" onSubmit={e => submit(e, "sections", { semester_id: semesterId, name: sectionName, capacity: sectionCapacity ? Number(sectionCapacity) : null }, () => { setNotice("Section created. Your academic structure is taking shape."); }, "Section created.")}>
          <div><div className="setup-eyebrow">STEP 7 · SECTIONS</div><h2>Create class sections</h2><p>Assign section labels and optional student capacity to a semester.</p></div>
          <label>Semester<select required value={semesterId} onChange={e => setSemesterId(e.target.value)}><option value="">Select semester</option>{semesters.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
          <label>Section name<input required value={sectionName} onChange={e => setSectionName(e.target.value)} placeholder="A" /></label>
          <label>Student capacity<input type="number" min="1" max="10000" value={sectionCapacity} onChange={e => setSectionCapacity(e.target.value)} /></label>
          <button className="setup-primary" disabled={busy || !semesterId}>{busy ? "Saving…" : "Create section"}</button>
          <div className="setup-complete"><strong>Academic foundation configured.</strong><span>Next: student enrollment, faculty assignments, timetables and attendance operations.</span></div>
          <button type="button" className="setup-secondary" onClick={() => setStep(2)}>Review / add more structure ↺</button>
        </form>}
      </section>
      <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
    </main>
  );
}
