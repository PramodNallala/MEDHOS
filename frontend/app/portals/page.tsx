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
type Dashboard = { institution_id: string; institution_name: string; role: string; scope_label: string; metrics: { key: string; label: string; value: number; description: string }[]; departments: { id: string; name: string; code: string }[]; principal_academic_insights: { department_id: string; department_name: string; department_code: string; examinations_total: number; examinations_with_published_results: number; published_result_records: number; average_published_percentage: number | null }[]; faculty_subject_insights: { subject_code: string; subject_name: string; section_name: string; sessions_total: number; sessions_locked: number; sessions_draft: number; records_marked: number; present: number; absent: number; late: number; excused: number }[]; department_insights: { department_id: string; department_name: string; department_code: string; programs: number; sections: number; faculty: number; active_students: number; seat_capacity: number; occupied_seats: number; capacity_utilization_percent: number | null }[]; timetable_slots: { day_of_week: number; period_number: number; starts_at: string; ends_at: string; room_name: string | null; subject_code: string; subject_name: string; section_name: string }[] };
type TeachingAssignment = { id: string; academic_year_id: string; academic_year_name: string; subject_id: string; subject_code: string; subject_name: string; section_id: string; section_name: string; assignment_role: string };
type AttendanceSession = { id: string; session_date: string; period_number: number; subject_id: string; section_id: string; status: string; topic: string | null };
type RosterStudent = { student_enrollment_id: string; student_number: string; full_name: string };
type CorrectionRecord = { attendance_record_id: string; student_enrollment_id: string; student_number: string; full_name: string; status: string };
type PendingCorrection = { id: string; attendance_record_id: string; requested_by_user_id: string; previous_status: string; requested_status: string; reason: string; created_at: string; student_number: string; section_name: string; subject_code: string; session_date: string; period_number: number };

export default function StaffPortalsPage({ initialRole = "faculty", showRoleChooser = true }: { initialRole?: Role; showRoleChooser?: boolean }) {
  const [role, setRole] = useState<Role>(initialRole);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [access, setAccess] = useState<Access[]>([]);
  const [institutionId, setInstitutionId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [activePortal, setActivePortal] = useState(false);
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [teachingAssignments,setTeachingAssignments]=useState<TeachingAssignment[]>([]);
  const [attendanceSessions,setAttendanceSessions]=useState<AttendanceSession[]>([]);
  const [attendanceAssignmentId,setAttendanceAssignmentId]=useState("");
  const [attendanceDate,setAttendanceDate]=useState(new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,10));
  const [attendancePeriod,setAttendancePeriod]=useState("1");
  const [attendanceTopic,setAttendanceTopic]=useState("");
  const [activeAttendanceSession,setActiveAttendanceSession]=useState<AttendanceSession|null>(null);
  const [attendanceRoster,setAttendanceRoster]=useState<RosterStudent[]>([]);
  const [attendanceStatuses,setAttendanceStatuses]=useState<Record<string,string>>({});
  const [attendanceNotice,setAttendanceNotice]=useState("");
  const [pendingCorrections,setPendingCorrections]=useState<PendingCorrection[]>([]);
  const [correctionNotice,setCorrectionNotice]=useState("");
  const [correctionSessionId,setCorrectionSessionId]=useState("");
  const [correctionRecords,setCorrectionRecords]=useState<CorrectionRecord[]>([]);
  const [correctionRecordId,setCorrectionRecordId]=useState("");
  const [correctionRequestedStatus,setCorrectionRequestedStatus]=useState("present");
  const [correctionReason,setCorrectionReason]=useState("");

  const available = access.filter(item => item.role === role);
  const selected = access.find(item => item.institution_id === institutionId && item.role === role);
  const portal = portals.find(item => item.role === role)!;
  const workspaceNav: Record<Role, { label: string; href: string; icon: string }[]> = {
    faculty: [{label:"My overview",href:"#overview",icon:"◫"},{label:"Teaching operations",href:"#operations",icon:"✎"},{label:"My timetable",href:"#structure",icon:"◷"}],
    hod: [{label:"Department overview",href:"#overview",icon:"◫"},{label:"Academic approvals",href:"#operations",icon:"✓"},{label:"Department structure",href:"#structure",icon:"⌘"}],
    principal: [{label:"Institution overview",href:"#overview",icon:"◫"},{label:"Leadership & governance",href:"#operations",icon:"▤"},{label:"Academic structure",href:"#structure",icon:"▦"}],
    chairman: [{label:"Strategic overview",href:"#overview",icon:"◫"},{label:"Governance & oversight",href:"#operations",icon:"◇"},{label:"Institution portfolio",href:"#structure",icon:"▦"}],
  };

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
    setToken(""); setPassword(""); setAccess([]); setInstitutionId(""); setActivePortal(false); setDashboard(null); setTeachingAssignments([]); setAttendanceSessions([]); setActiveAttendanceSession(null); setAttendanceRoster([]); setAttendanceStatuses({}); setPendingCorrections([]); setCorrectionNotice(""); setCorrectionSessionId(""); setCorrectionRecords([]); setCorrectionRecordId(""); setCorrectionReason(""); setError("");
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
      setDashboard(result);
      if (role === "hod") {
        const correctionsResponse = await fetch(`${API}/api/v1/institutions/${selected.institution_id}/attendance/corrections/pending`, { headers: { Authorization: `Bearer ${token}` }, cache: "no-store" });
        const corrections = await correctionsResponse.json();
        if (!correctionsResponse.ok) throw new Error(corrections.detail || "Unable to load your department correction queue.");
        setPendingCorrections(corrections);
      }
      if (role === "faculty") {
        const attendanceBase = `${API}/api/v1/institutions/${selected.institution_id}/attendance`;
        const headers = { Authorization: `Bearer ${token}` };
        const [assignmentsResponse,sessionsResponse] = await Promise.all([
          fetch(`${attendanceBase}/teaching-assignments`,{headers,cache:"no-store"}),
          fetch(`${attendanceBase}/sessions`,{headers,cache:"no-store"}),
        ]);
        const [assignments,sessions] = await Promise.all([assignmentsResponse.json(),sessionsResponse.json()]);
        if (!assignmentsResponse.ok) throw new Error(assignments.detail || "Unable to load your teaching assignments.");
        if (!sessionsResponse.ok) throw new Error(sessions.detail || "Unable to load your attendance sessions.");
        setTeachingAssignments(assignments); setAttendanceSessions(sessions);
        setAttendanceAssignmentId(assignments[0]?.id || "");
      }
      setActivePortal(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load dashboard.");
    } finally { setBusy(false); }
  }

  async function loadCorrectionRecords(sessionId: string) {
    if (!selected) return;
    setBusy(true); setError(""); setCorrectionNotice("");
    try {
      const response = await fetch(`${API}/api/v1/institutions/${selected.institution_id}/attendance/sessions/${sessionId}/records`, {
        headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to load attendance records.");
      setCorrectionSessionId(sessionId); setCorrectionRecords(result);
      setCorrectionRecordId(result[0]?.attendance_record_id || "");
      setCorrectionRequestedStatus(result[0]?.status === "present" ? "absent" : "present");
      setCorrectionReason("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load attendance records.");
    } finally { setBusy(false); }
  }

  async function submitCorrectionRequest() {
    if (!selected || !correctionRecordId) return;
    setBusy(true); setError(""); setCorrectionNotice("");
    try {
      const response = await fetch(`${API}/api/v1/institutions/${selected.institution_id}/attendance/records/${correctionRecordId}/corrections`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ requested_status: correctionRequestedStatus, reason: correctionReason }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to submit correction request.");
      setCorrectionNotice("Correction request submitted to your department HOD for review.");
      setCorrectionReason("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to submit correction request.");
    } finally { setBusy(false); }
  }

  async function reviewCorrection(correctionId: string, decision: "approved" | "rejected") {
    if (!selected) return;
    setBusy(true); setError(""); setCorrectionNotice("");
    try {
      const response = await fetch(`${API}/api/v1/institutions/${selected.institution_id}/attendance/corrections/${correctionId}/review`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ decision, review_note: null }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to review correction.");
      setPendingCorrections(items => items.filter(item => item.id !== correctionId));
      setCorrectionNotice(decision === "approved" ? "Correction approved. The attendance record has been updated." : "Correction rejected. The original attendance record remains unchanged.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to review correction.");
    } finally { setBusy(false); }
  }

  async function startAttendance(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!selected) return;
    const assignment = teachingAssignments.find(item=>item.id===attendanceAssignmentId);
    if (!assignment) { setError("Choose one of your assigned classes."); return; }
    setBusy(true); setError(""); setAttendanceNotice("");
    try {
      const base = `${API}/api/v1/institutions/${selected.institution_id}/attendance`;
      const response = await fetch(`${base}/sessions`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({academic_year_id:assignment.academic_year_id,subject_id:assignment.subject_id,section_id:assignment.section_id,session_date:attendanceDate,period_number:Number(attendancePeriod),topic:attendanceTopic||null})});
      const session = await response.json(); if(!response.ok) throw new Error(session.detail||"Could not create attendance session.");
      setActiveAttendanceSession(session);
      const params = new URLSearchParams({subject_id:assignment.subject_id,academic_year_id:assignment.academic_year_id});
      const rosterResponse = await fetch(`${base}/sections/${assignment.section_id}/roster?${params.toString()}`,{headers:{Authorization:`Bearer ${token}`},cache:"no-store"});
      const roster = await rosterResponse.json(); if(!rosterResponse.ok) throw new Error(roster.detail||"Could not load the assigned student roster.");
      if(!roster.length) throw new Error("This section has no active student enrollments.");
      setAttendanceRoster(roster); setAttendanceStatuses({});
      const sessionsResponse=await fetch(`${base}/sessions`,{headers:{Authorization:`Bearer ${token}`},cache:"no-store"});
      if(sessionsResponse.ok) setAttendanceSessions(await sessionsResponse.json());
      setAttendanceNotice(`Roster loaded: ${roster.length} students. Select each student's attendance status before locking.`);
    } catch(err) { setError(err instanceof Error?err.message:"Could not start attendance."); }
    finally { setBusy(false); }
  }

  async function cancelAttendanceDraft() {
    if(!selected || !activeAttendanceSession) return;
    setBusy(true);setError("");setAttendanceNotice("");
    try {
      const response=await fetch(`${API}/api/v1/institutions/${selected.institution_id}/attendance/sessions/${activeAttendanceSession.id}/cancel`,{method:"POST",headers:{Authorization:`Bearer ${token}`}});
      const result=await response.json();if(!response.ok)throw new Error(result.detail||"Could not cancel attendance draft.");
      const sessionsResponse=await fetch(`${API}/api/v1/institutions/${selected.institution_id}/attendance/sessions`,{headers:{Authorization:`Bearer ${token}`},cache:"no-store"});
      if(sessionsResponse.ok)setAttendanceSessions(await sessionsResponse.json());
      setActiveAttendanceSession(null);setAttendanceRoster([]);setAttendanceStatuses({});
      setAttendanceNotice("Draft session cancelled. No attendance records were written.");
    } catch(err){setError(err instanceof Error?err.message:"Could not cancel attendance draft.");}
    finally{setBusy(false);}
  }

  async function submitAttendance() {
    if(!selected || !activeAttendanceSession) return;
    if(attendanceRoster.some(student=>!attendanceStatuses[student.student_enrollment_id])) {
      setError("Select an attendance status for every student before submitting."); return;
    }
    setBusy(true);setError("");setAttendanceNotice("");
    try {
      const response=await fetch(`${API}/api/v1/institutions/${selected.institution_id}/attendance/sessions/${activeAttendanceSession.id}/submit`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({records:attendanceRoster.map(student=>({student_enrollment_id:student.student_enrollment_id,status:attendanceStatuses[student.student_enrollment_id]}))})});
      const result=await response.json();if(!response.ok)throw new Error(result.detail||"Attendance submission failed.");
      const sessionsResponse=await fetch(`${API}/api/v1/institutions/${selected.institution_id}/attendance/sessions`,{headers:{Authorization:`Bearer ${token}`},cache:"no-store"});
      if(sessionsResponse.ok)setAttendanceSessions(await sessionsResponse.json());
      setAttendanceNotice(`Attendance locked successfully for ${result.record_count} students. This session is now read-only.`);
      setActiveAttendanceSession(null);setAttendanceRoster([]);setAttendanceStatuses({});
    } catch(err){setError(err instanceof Error?err.message:"Attendance submission failed.");}
    finally{setBusy(false);}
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
        {showRoleChooser && <div className="portal-role-grid">
          {portals.map(item => <a href={`/${item.role}`} key={item.role} className="portal-role-card">
            <span className="portal-role-icon">{item.label === "Faculty" ? "✎" : item.label === "HOD" ? "⌘" : item.label === "Principal" ? "▥" : "◇"}</span>
            <strong>{item.label} Login ↗</strong><small>{item.description}</small>
          </a>)}
          <a href="/admin" className="portal-role-card"><span className="portal-role-icon">⚙</span><strong>Admin Login ↗</strong><small>Platform operations, institution approvals, access governance and system oversight.</small></a>
        </div>}
        {!showRoleChooser && <form className="setup-form" onSubmit={login}>
          <div><div className="setup-eyebrow">{role.toUpperCase()} WORKSPACE</div><h2>{portal.title}</h2><p>Sign in to your dedicated {portal.label} workspace. MEDHOS verifies your active institution membership before granting access.</p></div>
          <label>Work email<input type="email" autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} placeholder="name@institution.edu" /></label>
          <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} placeholder="Enter your password" /></label>
          {error && <div className="setup-alert error" role="alert">{error}</div>}
          <button className="setup-primary" disabled={busy}>{busy ? "Verifying identity & role…" : `Sign in to ${portal.label} ↗`}</button>
          <a className="setup-secondary" href="/portals">← Back to all staff sign-ins</a>
        </form>}
      </> : null}
      {token && !activePortal && available.length > 0 && <div className="setup-form portal-institution-picker">
        <div><div className="setup-eyebrow">VERIFIED MEMBERSHIP</div><h2>Select institution</h2><p>Your account has an active {role.toUpperCase()} membership at the institution(s) below.</p></div>
        <label>Institution<select value={institutionId} onChange={e => setInstitutionId(e.target.value)}>{available.map(item => <option key={item.institution_id} value={item.institution_id}>{item.institution_name}</option>)}</select></label>
        <button type="button" className="setup-primary" disabled={!selected || busy} onClick={openWorkspace}>{busy ? "Loading role dashboard…" : `Open ${portal.label} workspace ↗`}</button>
        <button type="button" className="setup-secondary" onClick={signOut}>Sign out</button>
      </div>}
      {activePortal && selected && <div className={`staff-workspace role-workspace role-${role}`}>
        <nav className="role-workspace-nav" aria-label={`${portal.label} dashboard navigation`}>{workspaceNav[role].map(item=><a key={item.href} href={item.href}><span>{item.icon}</span>{item.label}</a>)}</nav>
        <div className="staff-workspace-top"><div><div className="setup-eyebrow">{selected.institution_name.toUpperCase()}</div><h2>{portal.label} Workspace</h2><p>{portal.description}</p></div><button className="setup-secondary" onClick={signOut}>Sign out</button></div>
        <div className="staff-welcome"><span className="staff-welcome-icon">✦</span><div><strong>Welcome to MEDHOS, {portal.label}.</strong><span>Your identity and {role.toUpperCase()} access were verified against this institution's active membership.</span></div></div>
        {error && <div className="setup-alert error" role="alert">{error}</div>}
        {(role === "chairman" || role === "principal") && <div className="staff-admin-links" id="operations">
          <a className="setup-secondary" href="/institution/staff">Staff invitations & access ↗</a>
          <a className="setup-secondary" href="/institution/academic-staff">Faculty & HOD management ↗</a>
          <a className="setup-secondary" href="/institution/setup">Academic structure setup ↗</a>
        </div>}
        {dashboard && <>
          <div className="staff-dashboard-heading" id="overview"><div><div className="setup-eyebrow">LIVE INSTITUTION DATA</div><h3>{dashboard.scope_label}</h3><p>Metrics are retrieved from MEDHOS academic records and scoped to your verified role.</p></div><button className="setup-secondary" onClick={openWorkspace} disabled={busy}>Refresh ↻</button></div>
          <div className="staff-module-grid">
            {dashboard.metrics.map((metric,index)=><article className="staff-module staff-metric" key={metric.key}><span>0{index+1}</span><strong>{metric.value.toLocaleString("en-IN")}</strong><b>{metric.label}</b><small>{metric.description}</small></article>)}
          </div>
          {(role === "principal" || role === "chairman") && <section className={`staff-leadership-brief leadership-${role}`} id="operations">
            <div className="staff-leadership-copy">
              <div className="setup-eyebrow">{role === "principal" ? "INSTITUTIONAL EXECUTION" : "STRATEGIC GOVERNANCE"}</div>
              <h3>{role === "principal" ? "Institution performance & academic oversight" : "Institution strategy & governance overview"}</h3>
              <p>{role === "principal"
                ? "Use this institution-wide snapshot to coordinate academic structure, faculty leadership and operational follow-through. Every figure below comes from the verified institution dashboard."
                : "Review the institution's current operating footprint and academic structure. This workspace is intentionally institution-scoped; cross-institution comparisons and financial consolidation will appear only when their governed data services are available."}</p>
            </div>
            <div className="staff-leadership-facts">
              <article><span>REPORTING SCOPE</span><strong>{dashboard.scope_label}</strong></article>
              <article><span>REGISTERED DEPARTMENTS</span><strong>{dashboard.departments.length.toLocaleString("en-IN")}</strong></article>
              <article><span>DATA SOURCE</span><strong>Verified institution records</strong></article>
            </div>
            <div className="staff-leadership-actions">
              <a className="setup-secondary" href="/institution/academic-staff">Review faculty & HOD access ↗</a>
              <a className="setup-secondary" href="/institution/setup">Review academic structure ↗</a>
            </div>
          </section>}

          {(role === "principal" || role === "chairman") && <section className={`principal-academic-intelligence ${role === "chairman" ? "chairman-academic-intelligence" : ""}`} aria-label="Institution academic performance intelligence">
            <div className="setup-eyebrow">{role === "chairman" ? "STRATEGIC ACADEMIC PORTFOLIO" : "ACADEMIC PERFORMANCE INTELLIGENCE"}</div>
            <h3>{role === "chairman" ? "Portfolio-wide academic outcomes" : "Department examination & results overview"}</h3>
            <p>{role === "chairman" ? "Review published academic outcomes across this institution portfolio. Unpublished marks are excluded; cross-institution comparisons remain unavailable until governed multi-institution reporting is enabled." : "Performance averages use published student results only. Unpublished marks are excluded. No pass-rate is inferred without an institution-defined grading threshold."}</p>
            {dashboard.principal_academic_insights.length ? <div className="principal-academic-grid">
              {dashboard.principal_academic_insights.map(item => <article className="principal-academic-card" key={item.department_id}>
                <div className="principal-academic-title"><strong>{item.department_name}</strong><span>{item.department_code}</span></div>
                <div className="principal-academic-stats">
                  <div><b>{item.examinations_total}</b><span>Examinations</span></div>
                  <div><b>{item.examinations_with_published_results}</b><span>With published results</span></div>
                  <div><b>{item.published_result_records.toLocaleString("en-IN")}</b><span>Published records</span></div>
                </div>
                <div className="principal-academic-average"><span>Average published score</span><strong>{item.average_published_percentage === null ? "Not available" : `${item.average_published_percentage.toFixed(2)}%`}</strong></div>
              </article>)}
            </div> : <div className="principal-academic-empty">No department examination records are available yet. Academic performance will appear here after examinations and published results are recorded.</div>}
          </section>}

          {role==="faculty" && <section className="staff-department-list" id="operations"><div className="setup-eyebrow">FACULTY OPERATIONS</div><h3>Mark class attendance</h3><p>Only classes assigned to your verified faculty profile are available. Every active student must receive one status before the session is locked.</p>
            {!activeAttendanceSession ? <form className="staff-attendance-form" onSubmit={startAttendance}>
              <label>Assigned subject & section<select required value={attendanceAssignmentId} onChange={e=>setAttendanceAssignmentId(e.target.value)}><option value="">Select assigned class</option>{teachingAssignments.map(item=><option key={item.id} value={item.id}>{item.subject_code} · {item.subject_name} — {item.section_name} ({item.academic_year_name})</option>)}</select></label>
              <label>Class date<input type="date" required value={attendanceDate} onChange={e=>setAttendanceDate(e.target.value)}/></label>
              <label>Period number<input type="number" min="1" max="20" required value={attendancePeriod} onChange={e=>setAttendancePeriod(e.target.value)}/></label>
              <label>Topic covered (optional)<input value={attendanceTopic} onChange={e=>setAttendanceTopic(e.target.value)} maxLength={240} placeholder="e.g. Context-free grammars"/></label>
              <button className="setup-primary" disabled={busy||!teachingAssignments.length}>{busy?"Loading roster…":"Create session & load student roster ↗"}</button>
            </form> : <div className="staff-attendance-roster"><div className="staff-attendance-session"><strong>{activeAttendanceSession.session_date} · Period {activeAttendanceSession.period_number}</strong><span>{attendanceRoster.length} active students · Draft session</span></div>
              {attendanceRoster.map(student=><label className="staff-attendance-student" key={student.student_enrollment_id}><span><strong>{student.full_name}</strong><small>{student.student_number}</small></span><select required value={attendanceStatuses[student.student_enrollment_id]||""} onChange={e=>setAttendanceStatuses(current=>({...current,[student.student_enrollment_id]:e.target.value}))}><option value="">Choose status</option><option value="present">Present</option><option value="absent">Absent</option><option value="late">Late</option><option value="excused">Excused</option></select></label>)}
              <button className="setup-primary" disabled={busy||attendanceRoster.length===0||attendanceRoster.some(student=>!attendanceStatuses[student.student_enrollment_id])} onClick={submitAttendance}>{busy?"Saving attendance…":"Submit & lock attendance ↗"}</button>
              <button className="setup-secondary" disabled={busy} onClick={cancelAttendanceDraft}>Cancel draft</button>
            </div>}
            {attendanceNotice && <div className="setup-alert" role="status">{attendanceNotice}</div>}
            {dashboard.faculty_subject_insights.length > 0 && <section className="faculty-subject-intelligence" aria-label="Subject-wise teaching intelligence">
              <div className="setup-eyebrow">TEACHING INTELLIGENCE</div>
              <h3>Subject-wise attendance activity</h3>
              <p>Counts are calculated from your recorded attendance sessions and student records. Draft sessions are shown separately from locked sessions.</p>
              <div className="faculty-subject-grid">{dashboard.faculty_subject_insights.map(item => <article className="faculty-subject-card" key={item.subject_code + item.section_name}>
                <div><strong>{item.subject_name}</strong><span>{item.subject_code} · {item.section_name}</span></div>
                <div className="faculty-subject-session-stats">
                  <span><b>{item.sessions_total}</b>Sessions</span>
                  <span><b>{item.sessions_locked}</b>Locked</span>
                  <span><b>{item.sessions_draft}</b>Drafts</span>
                  <span><b>{item.records_marked}</b>Records</span>
                </div>
                <div className="faculty-subject-attendance-breakdown">
                  <span>Present <b>{item.present}</b></span><span>Absent <b>{item.absent}</b></span>
                  <span>Late <b>{item.late}</b></span><span>Excused <b>{item.excused}</b></span>
                </div>
              </article>)}</div>
            </section>}
            <div className="faculty-attendance-pulse" aria-label="Attendance session summary">
              <article><span>TOTAL SESSIONS</span><strong>{attendanceSessions.length}</strong></article>
              <article><span>LOCKED</span><strong>{attendanceSessions.filter(item=>item.status==="locked").length}</strong></article>
              <article><span>DRAFTS</span><strong>{attendanceSessions.filter(item=>item.status==="draft").length}</strong></article>
              <article><span>ASSIGNED CLASSES</span><strong>{teachingAssignments.length}</strong></article>
            </div>
            <div className="staff-attendance-history"><h4>My attendance sessions</h4>{attendanceSessions.length?attendanceSessions.slice(0,8).map(item=><article key={item.id}><span>{item.session_date} · Period {item.period_number}</span><strong>{item.status.toUpperCase()}</strong>{item.status==="locked" && <button className="setup-secondary" disabled={busy} onClick={()=>loadCorrectionRecords(item.id)}>Request correction</button>}</article>):<p>No attendance sessions recorded yet.</p>}</div>
            {correctionSessionId && <div className="staff-correction-request">
              <h4>Request attendance correction</h4>
              <p>Select the student record and explain why the locked status needs correction. The HOD must review your request.</p>
              <label>Student record<select value={correctionRecordId} onChange={event=>{const record=correctionRecords.find(item=>item.attendance_record_id===event.target.value);setCorrectionRecordId(event.target.value);if(record)setCorrectionRequestedStatus(record.status==="present"?"absent":"present");}}>{correctionRecords.map(item=><option key={item.attendance_record_id} value={item.attendance_record_id}>{item.student_number} · {item.full_name} · {item.status.toUpperCase()}</option>)}</select></label>
              <label>Requested status<select value={correctionRequestedStatus} onChange={event=>setCorrectionRequestedStatus(event.target.value)}><option value="present">Present</option><option value="absent">Absent</option><option value="late">Late</option><option value="excused">Excused</option></select></label>
              <label>Reason (minimum 10 characters)<textarea value={correctionReason} onChange={event=>setCorrectionReason(event.target.value)} minLength={10} maxLength={1000} rows={3} placeholder="Explain the attendance correction with relevant details."/></label>
              <div className="staff-correction-actions"><button className="setup-primary" disabled={busy||!correctionRecordId||correctionReason.trim().length<10} onClick={submitCorrectionRequest}>Submit correction request</button><button className="setup-secondary" disabled={busy} onClick={()=>{setCorrectionSessionId("");setCorrectionRecords([]);}}>Close</button></div>
            </div>}
          </section>}
          {role === "hod" && <section className="hod-approval-pulse" aria-label="Department approval summary">
            <div><span className="setup-eyebrow">DEPARTMENT QUALITY CONTROL</span><h3>Approval workload</h3><p>Live requests awaiting your review, limited to departments where your HOD assignment is active.</p></div>
            <div className="hod-approval-count"><strong>{pendingCorrections.length}</strong><span>{pendingCorrections.length===1?"REQUEST PENDING":"REQUESTS PENDING"}</span></div>
            <div className="hod-approval-foot"><span>{dashboard.departments.length} department(s) in your verified scope</span><span>{pendingCorrections.length===0?"No outstanding attendance corrections":"Review required"}</span></div>
          </section>}
          {role === "hod" && <section className="staff-department-list" id="operations">
            <div className="setup-eyebrow">ACADEMIC QUALITY · APPROVAL QUEUE</div>
            <h3>Attendance correction requests</h3>
            <p>Review requests only from departments where you hold an active HOD assignment. Approval updates the locked attendance record; rejection preserves its original status.</p>
            {correctionNotice && <div className="setup-alert" role="status">{correctionNotice}</div>}
            {pendingCorrections.length ? <div className="staff-attendance-history">
              {pendingCorrections.map(item => <article key={item.id} className="staff-correction-item">
                <div><strong>{item.student_number} · {item.section_name}</strong><span>{item.subject_code} · {item.session_date} · Period {item.period_number}</span><span>{item.previous_status.toUpperCase()} → {item.requested_status.toUpperCase()}</span><small>Reason: {item.reason}</small></div>
                <div className="staff-correction-actions">
                  <button className="setup-primary" disabled={busy} onClick={() => reviewCorrection(item.id, "approved")}>Approve</button>
                  <button className="setup-secondary" disabled={busy} onClick={() => reviewCorrection(item.id, "rejected")}>Reject</button>
                </div>
              </article>)}
            </div> : <p>No pending correction requests in your department scope.</p>}
          </section>}
          {dashboard.timetable_slots.length>0 && <section className="staff-department-list" id="structure"><div className="setup-eyebrow">FACULTY WEEKLY SCHEDULE</div><h3>My scheduled classes</h3><div className="staff-timetable-list">{dashboard.timetable_slots.map((slot,index)=><article key={`${slot.day_of_week}-${slot.period_number}-${index}`}><div><strong>{["","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"][slot.day_of_week]} · Period {slot.period_number}</strong><span>{slot.subject_code} · {slot.subject_name} · {slot.section_name}</span></div><small>{slot.starts_at.slice(0,5)}–{slot.ends_at.slice(0,5)} · {slot.room_name||"Room TBA"}</small></article>)}</div></section>}
          {role === "hod" && dashboard.department_insights.length > 0 && <section className="staff-department-list hod-department-intelligence" id="structure">
            <div className="setup-eyebrow">LIVE DEPARTMENT INTELLIGENCE</div>
            <h3>Department capacity & academic footprint</h3>
            <p>Counts are scoped to your active HOD assignments. Capacity utilization is shown only where section capacity has been configured.</p>
            <div className="hod-department-grid">{dashboard.department_insights.map(item => <article key={item.department_id}>
              <div className="hod-department-title"><strong>{item.department_name}</strong><span>{item.department_code}</span></div>
              <div className="hod-department-stats">
                <div><strong>{item.programs.toLocaleString("en-IN")}</strong><span>PROGRAMS</span></div>
                <div><strong>{item.sections.toLocaleString("en-IN")}</strong><span>SECTIONS</span></div>
                <div><strong>{item.faculty.toLocaleString("en-IN")}</strong><span>FACULTY</span></div>
                <div><strong>{item.active_students.toLocaleString("en-IN")}</strong><span>ACTIVE STUDENTS</span></div>
              </div>
              <div className="hod-capacity-track"><div><span>SECTION CAPACITY</span><strong>{item.occupied_seats.toLocaleString("en-IN")} / {item.seat_capacity.toLocaleString("en-IN")} seats</strong></div>
                {item.capacity_utilization_percent !== null ? <><div className="hod-capacity-bar"><span style={{width:`${Math.min(item.capacity_utilization_percent,100)}%`}} /></div><small>{item.capacity_utilization_percent}% utilized{item.capacity_utilization_percent>100?" · Above configured capacity":""}</small></> : <small>Capacity not configured — utilization unavailable.</small>}
              </div>
            </article>)}</div>
          </section>}
          {dashboard.departments.length>0 && <section className="staff-department-list" id="structure"><div className="setup-eyebrow">{role==="hod"?"YOUR LEADERSHIP SCOPE":"ACADEMIC STRUCTURE"}</div><h3>{role==="hod"?"Assigned departments":"Departments"}</h3><div className="staff-department-grid">{dashboard.departments.map(department=><article key={department.id}><strong>{department.name}</strong><span>{department.code}</span></article>)}</div></section>}
          <div className="setup-alert">Live summary only: detailed attendance workflows, assessment analytics, approvals, finance intelligence and JARVIS actions are separate upcoming modules.</div>
        </>}
      </div>}
    </section>
    <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
  </main>;
}
