"use client";

import { useEffect, useState } from "react";
import type { FormEvent } from "react";

type Institution = { id: string; name: string; slug: string; city: string | null; state: string | null; country: string | null; logo_url: string | null };

type TokenResponse = {
  access_token: string;
  user: { full_name: string; email: string };
};

type Dashboard = {
  student: {
    full_name: string;
    email: string;
    student_number: string;
    institution_id: string;
    program: string;
    department: string;
    academic_year: string;
    semester_number: number | null;
    section: string | null;
  };
  attendance: {
    total_sessions: number;
    present: number;
    late: number;
    absent: number;
    excused: number;
    attendance_percentage: number;
  };
  subject_attendance: Array<{
    subject_code: string;
    subject_name: string;
    total_sessions: number;
    present: number;
    late: number;
    absent: number;
    excused: number;
    attendance_percentage: number;
  }>;
  published_results: Array<{
    examination_title: string;
    exam_type: string;
    exam_date: string;
    subject_code: string;
    subject_name: string;
    marks_obtained: number;
    maximum_marks: number;
    percentage: number;
    grade: string | null;
    remarks: string | null;
  }>;
  fee_invoices: Array<{
    invoice_number: string;
    issued_on: string;
    due_on: string;
    total_amount: number;
    amount_paid: number;
    balance_due: number;
    currency: string;
    status: string;
  }>;
  recent_payments: Array<{
    amount: number;
    currency: string;
    payment_method: string;
    status: string;
    paid_at: string | null;
    receipt_number: string | null;
  }>;
  outstanding_balance: number;
  currency: string;
  attendance_threshold_percentage: number;
  attendance_alerts: Array<{
    scope: string;
    subject_code: string | null;
    attendance_percentage: number;
    threshold_percentage: number;
    additional_classes_needed: number;
    severity: "warning" | "critical";
  }>;
  performance_summary: {
    published_exams: number;
    average_percentage: number | null;
    latest_percentage: number | null;
    trend: "improving" | "declining" | "stable" | "insufficient_data";
  };
  improvement_recommendations: string[];
};

const API_URL = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";

function money(value: number, currency: string) {
  if (currency === "MULTI") return "Multiple currencies";
  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: currency || "INR",
      maximumFractionDigits: 2,
    }).format(value);
  } catch {
    return `${currency} ${value.toFixed(2)}`;
  }
}

function dateLabel(value: string) {
  return new Date(value).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function initials(name: string) {
  return name.split(" ").filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
}

export default function HomePage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [institutionId, setInstitutionId] = useState("");
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [institutionLoading, setInstitutionLoading] = useState(true);
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    fetch(`${API_URL}/api/v1/institutions`, { cache: "no-store" })
      .then(async (response) => {
        if (!response.ok) throw new Error("Unable to load the institution directory.");
        return response.json();
      })
      .then((payload: { items?: Institution[] }) => {
        if (!cancelled) {
          const items = payload.items || [];
          setInstitutions(items);
          if (items.length === 1) setInstitutionId(items[0].id);
        }
      })
      .catch(() => {
        if (!cancelled) setError("Institution directory is unavailable. Please try again later.");
      })
      .finally(() => { if (!cancelled) setInstitutionLoading(false); });
    return () => { cancelled = true; };
  }, []);

  async function loadDashboard(token: string, institution: string) {
    const response = await fetch(
      `${API_URL}/api/v1/students/me/dashboard?institution_id=${encodeURIComponent(institution)}`,
      { headers: { Authorization: `Bearer ${token}` }, cache: "no-store" },
    );
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || "Unable to load your student dashboard.");
    }
    setDashboard(payload as Dashboard);
  }

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    if (!institutionId) {
      setError("Choose your institution before signing in.");
      setLoading(false);
      return;
    }
    try {
      const response = await fetch(`${API_URL}/api/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Login failed. Check your credentials.");
      await loadDashboard((payload as TokenResponse).access_token, institutionId.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  function signOut() {
    setDashboard(null);
    setPassword("");
    setError("");
  }

  if (!dashboard) {
    return (
      <main className="login-shell">
        <div className="login-orb login-orb-one" />
        <div className="login-orb login-orb-two" />
        <section className="login-card">
          <div className="brand-lockup">
            <div className="brand-mark">M</div>
            <div><strong>MEDHOS</strong><span>AI-NATIVE OPERATING LAYER</span><span className="brand-tagline">People | Process | AI | Campuses — A Brighter Tomorrow</span></div>
          </div>
          <div className="eyebrow">STUDENT INTELLIGENCE PORTAL</div>
          <h1>Your campus.<br /><span>Your intelligence.</span></h1>
          <p className="login-copy">A clearer view of your academic journey. Sign in to see your live attendance, results and fee records.</p>
          <form className="login-form" onSubmit={handleLogin}>
            <label htmlFor="email">Email address</label>
            <input id="email" type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@college.edu" />
            <label htmlFor="password">Password</label>
            <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password" />
            <label htmlFor="institution">Your institution</label>
            <select id="institution" required value={institutionId} onChange={(event) => setInstitutionId(event.target.value)} disabled={institutionLoading || institutions.length === 0}>
              <option value="">{institutionLoading ? "Loading institutions…" : institutions.length ? "Select your institution" : "No active institutions available"}</option>
              {institutions.map((institution) => <option key={institution.id} value={institution.id}>{institution.name}{institution.city ? ` · ${institution.city}` : ""}</option>)}
            </select>
            {!institutionLoading && institutions.length === 0 && <p className="institution-empty">Institutions appear here after MEDHOS platform approval.</p>}
            {error && <div className="error-message" role="alert">{error}</div>}
            <button className="primary-button login-button" disabled={loading} type="submit">{loading ? "Connecting securely…" : "Open my dashboard"} <span>↗</span></button>
          </form>
          <div className="login-foot"><span className="status-dot" /> Secure student access <span>·</span> Academic data stays private</div>
          <a className="staff-login-link" href="/portals">Faculty · HOD · Principal · Chairman · Admin login ↗</a>
        </section>
        <aside className="login-aside">
          <div className="aside-kicker">AI-NATIVE OPERATING LAYER FOR EDUCATIONAL INSTITUTIONS</div>
          <div className="aside-visual">
            <div className="orbit orbit-a" /><div className="orbit orbit-b" />
            <div className="orbit-core"><span>M</span></div>
            <div className="orbit-tag tag-top">ACADEMICS</div>
            <div className="orbit-tag tag-right">SKILLS</div>
            <div className="orbit-tag tag-bottom">INTELLIGENCE</div>
          </div>
          <h2>More than a dashboard.</h2>
          <p>One connected space for academic progress, skills growth and the next step in your career.</p>
          <div className="aside-version">MEDHOS · VERSION 0.1.00</div>
        </aside>
      </main>
    );
  }

  const student = dashboard.student;
  const attendancePercent = Math.max(0, Math.min(100, Number(dashboard.attendance.attendance_percentage) || 0));

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="sidebar-brand" href="#"><div className="brand-mark">M</div><div><strong>MEDHOS</strong><span>STUDENT OS</span></div></a>
        <div className="nav-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          <a className="nav-item active" href="#overview"><span>◫</span> Overview</a>
          <a className="nav-item" href="#attendance"><span>◷</span> Attendance</a>
          <a className="nav-item" href="#results"><span>▤</span> Results</a>
          <a className="nav-item" href="#fees"><span>₹</span> Fees & payments</a>
          <a className="nav-item nav-disabled" href="#skills"><span>✳</span> SkillMatrix <small>SOON</small></a>
          <a className="nav-item nav-disabled" href="#jarvis"><span>✧</span> JARVIS AI <small>SOON</small></a>
        </nav>
        <div className="sidebar-bottom">
          <div className="help-card"><div className="help-icon">✦</div><strong>Keep growing.</strong><p>Your academic journey is just one part of your potential.</p></div>
          <button className="signout-button" onClick={signOut}><span>↪</span> Sign out</button>
          <div className="sidebar-version">MEDHOS v0.1.00 · 404 ENGINEERS</div>
        </div>
      </aside>

      <section className="main-panel" id="overview">
        <header className="topbar">
          <div><div className="breadcrumb">Workspace <span>/</span> Student overview</div><div className="topbar-title">Student Dashboard</div></div>
          <div className="topbar-right"><div className="live-pill"><span className="status-dot" /> LIVE DATA</div><div className="avatar">{initials(student.full_name)}</div><button className="topbar-signout" onClick={signOut}>Sign out</button></div>
        </header>

        <div className="dashboard-content">
          <section className="welcome-row">
            <div><div className="eyebrow">YOUR ACADEMIC COMMAND CENTER</div><h1>Good to see you, {student.full_name.split(" ")[0]} <span>✦</span></h1><p>Here’s your academic snapshot. Keep moving forward.</p></div>
            <div className="semester-chip"><span className="chip-dot" /> {student.academic_year}{student.semester_number ? ` · Semester ${student.semester_number}` : ""}</div>
          </section>

          <section className="identity-strip">
            <div className="identity-avatar">{initials(student.full_name)}</div>
            <div className="identity-main"><strong>{student.full_name}</strong><span>{student.student_number} <i>·</i> {student.program}</span></div>
            <div className="identity-meta"><span>DEPARTMENT</span><strong>{student.department}</strong></div>
            <div className="identity-meta"><span>SECTION</span><strong>{student.section || "Not assigned"}</strong></div>
            <div className="identity-meta"><span>ACADEMIC YEAR</span><strong>{student.academic_year}</strong></div>
          </section>

          <section className="metric-grid" aria-label="Academic summary">
            <article className="metric-card attendance-metric"><div className="metric-top"><span>ATTENDANCE</span><span className="metric-icon">◷</span></div><div className="metric-value">{attendancePercent.toFixed(1)}<small>%</small></div><div className="metric-foot"><span className="metric-positive">●</span> {dashboard.attendance.present + dashboard.attendance.late} attended <span>·</span> {dashboard.attendance.total_sessions} sessions</div><div className="mini-track"><span style={{ width: `${attendancePercent}%` }} /></div></article>
            <article className="metric-card"><div className="metric-top"><span>PUBLISHED RESULTS</span><span className="metric-icon purple">▤</span></div><div className="metric-value">{dashboard.published_results.length.toString().padStart(2, "0")}</div><div className="metric-foot">Latest published exam records</div><div className="metric-bottom-label">ACADEMIC PERFORMANCE</div></article>
            <article className="metric-card"><div className="metric-top"><span>OUTSTANDING FEES</span><span className="metric-icon amber">₹</span></div><div className="metric-value metric-money">{money(Number(dashboard.outstanding_balance), dashboard.currency)}</div><div className="metric-foot">Current invoice balance</div><div className="metric-bottom-label">FINANCE OVERVIEW</div></article>
            <article className="metric-card"><div className="metric-top"><span>SUBJECTS TRACKED</span><span className="metric-icon blue">⌘</span></div><div className="metric-value">{dashboard.subject_attendance.length.toString().padStart(2, "0")}</div><div className="metric-foot">Subjects with recorded attendance</div><div className="metric-bottom-label">LEARNING ACTIVITY</div></article>
          </section>

          <section className="content-grid">
            <article className="panel attendance-panel" id="attendance">
              <div className="panel-heading"><div><div className="eyebrow">CONSISTENCY BUILDS RESULTS</div><h2>Attendance intelligence</h2></div><span className="panel-badge">SUBJECT-WISE</span></div>
              <div className="attendance-overview"><div className="attendance-ring" style={{ background: `conic-gradient(#8b83ff ${attendancePercent * 3.6}deg, #252a3a 0deg)` }}><div><strong>{attendancePercent.toFixed(1)}%</strong><span>OVERALL</span></div></div><div className="attendance-legend"><div><span className="legend-dot present" /> Present <strong>{dashboard.attendance.present}</strong></div><div><span className="legend-dot late" /> Late <strong>{dashboard.attendance.late}</strong></div><div><span className="legend-dot absent" /> Absent <strong>{dashboard.attendance.absent}</strong></div><div><span className="legend-dot excused" /> Excused <strong>{dashboard.attendance.excused}</strong></div></div></div>
              <div className="subject-list">{dashboard.subject_attendance.length ? dashboard.subject_attendance.map((subject) => <div className="subject-row" key={subject.subject_code}><div className="subject-name"><strong>{subject.subject_code}</strong><span>{subject.subject_name}</span></div><div className="subject-track"><span style={{ width: `${Math.max(0, Math.min(100, Number(subject.attendance_percentage)))}%` }} /></div><strong className="subject-percent">{Number(subject.attendance_percentage).toFixed(1)}%</strong></div>) : <div className="empty-state">No locked attendance sessions are available yet.</div>}</div>
            </article>

            <article className="panel results-panel" id="results">
              <div className="panel-heading"><div><div className="eyebrow">YOUR ACADEMIC RECORD</div><h2>Recent results</h2></div><span className="panel-badge">LATEST 20</span></div>
                            <div className="performance-summary">
                <div><span>PUBLISHED EXAM AVERAGE</span><strong>{dashboard.performance_summary.average_percentage===null?"—":`${Number(dashboard.performance_summary.average_percentage).toFixed(1)}%`}</strong></div>
                <div><span>LATEST RESULT</span><strong>{dashboard.performance_summary.latest_percentage===null?"—":`${Number(dashboard.performance_summary.latest_percentage).toFixed(1)}%`}</strong></div>
                <div><span>PERFORMANCE TREND</span><strong className={`trend-${dashboard.performance_summary.trend}`}>{dashboard.performance_summary.trend.replaceAll("_"," ")}</strong></div>
              </div>
              {dashboard.published_results.length ? <div className="table-wrap"><table><thead><tr><th>SUBJECT / EXAM</th><th>MARKS</th><th>GRADE</th></tr></thead><tbody>{dashboard.published_results.slice(0, 6).map((result, index) => <tr key={`${result.subject_code}-${result.examination_title}-${index}`}><td><strong>{result.subject_code}</strong><span>{result.subject_name}</span><small>{result.examination_title} · {dateLabel(result.exam_date)}</small></td><td><strong>{Number(result.marks_obtained).toFixed(1)}<small> / {Number(result.maximum_marks).toFixed(1)}</small></strong></td><td><span className="grade-pill">{result.grade || `${Number(result.percentage).toFixed(0)}%`}</span></td></tr>)}</tbody></table></div> : <div className="empty-state tall">Your published examination results will appear here.</div>}
            </article>
          </section>

          {dashboard.improvement_recommendations.length > 0 && <section className="academic-recommendations">
            <div className="eyebrow">NEXT BEST ACTIONS</div><h2>Your academic action plan</h2>
            <div>{dashboard.improvement_recommendations.map((item,index)=><article key={index}><span>{String(index+1).padStart(2,"0")}</span><p>{item}</p></article>)}</div>
          </section>}
          <section className="content-grid lower-grid">
            <article className="panel fees-panel" id="fees">
              <div className="panel-heading"><div><div className="eyebrow">STAY FINANCIALLY ON TRACK</div><h2>Fees & payments</h2></div><span className="panel-badge">{dashboard.fee_invoices.length} INVOICES</span></div>
              {dashboard.fee_invoices.length ? <div className="invoice-list">{dashboard.fee_invoices.slice(0, 5).map((invoice) => <div className="invoice-row" key={invoice.invoice_number}><div className="invoice-icon">₹</div><div className="invoice-info"><strong>{invoice.invoice_number}</strong><span>Due {dateLabel(invoice.due_on)}</span></div><div className="invoice-amount"><strong>{money(Number(invoice.balance_due), invoice.currency)}</strong><span className={Number(invoice.balance_due) > 0 ? "due-status" : "paid-status"}>{Number(invoice.balance_due) > 0 ? "Balance due" : "Settled"}</span></div></div>)}</div> : <div className="empty-state">No fee invoices are available for this enrollment.</div>}
              <div className="recent-payment-title">RECENT PAYMENTS</div>
              {dashboard.recent_payments.length ? dashboard.recent_payments.slice(0, 3).map((payment, index) => <div className="payment-row" key={`${payment.receipt_number || payment.paid_at || "payment"}-${index}`}><span>{payment.receipt_number || payment.payment_method}</span><strong>{money(Number(payment.amount), payment.currency)}</strong><small>{payment.status}</small></div>) : <div className="empty-state compact">No payment records yet.</div>}
            </article>
            <article className="jarvis-panel" id="jarvis"><div className="jarvis-glow" /><div className="jarvis-top"><div className="jarvis-symbol">✧</div><span>AI COMPANION · NEXT MILESTONE</span></div><h2>Meet JARVIS.</h2><p>Your future academic companion — designed to help you understand concepts, plan your learning and make smarter decisions.</p><div className="jarvis-prompt"><span>✦</span> Ask. Learn. Build. Grow.</div><div className="jarvis-coming">JARVIS integration is under development.</div></article>
          </section>
          <footer className="dashboard-footer"><span>MEDHOS · AI-NATIVE UNIVERSITY OPERATING SYSTEM</span><span>FAST <i>·</i> RELIABLE <i>·</i> EFFICIENT <i>·</i> SECURE <i>·</i> UNIQUE</span></footer>
        </div>
      </section>
    </main>
  );
}
