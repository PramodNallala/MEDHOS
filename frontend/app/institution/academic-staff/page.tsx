"use client";

import { useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";
type Access = { institution_id: string; institution_name: string; role: string };
type Department = { id: string; name: string; code: string };
type Subject = { id: string; program_id: string; code: string; name: string; credits: string; subject_type: string };
type Program = { id: string; name: string; code: string };
type AcademicYear = { id: string; name: string; starts_on: string; ends_on: string };
type Section = { id: string; name: string; semester_id: string };
type TimetableSlot = { id: string; section_id: string; subject_id: string; faculty_profile_id: string; academic_year_id: string; day_of_week: number; period_number: number; starts_at: string; ends_at: string; room_name: string | null; status: string };
type Faculty = { id: string; user_id: string; employee_number: string; designation: string | null; specialization: string | null; status: string };
type EligibleUser = { user_id: string; email: string; full_name: string; role: string };
type Head = { id: string; department_id: string; faculty_profile_id: string; starts_on: string; ends_on: string | null } | null;

export default function AcademicStaffPage() {
  const [email,setEmail]=useState(""); const [password,setPassword]=useState("");
  const [token,setToken]=useState(""); const [access,setAccess]=useState<Access[]>([]);
  const [institutionId,setInstitutionId]=useState(""); const [departments,setDepartments]=useState<Department[]>([]);
  const [subjects,setSubjects]=useState<Subject[]>([]); const [programs,setPrograms]=useState<Program[]>([]); const [academicYears,setAcademicYears]=useState<AcademicYear[]>([]); const [sections,setSections]=useState<Section[]>([]);
  const [timetableSlots,setTimetableSlots]=useState<TimetableSlot[]>([]); const [slotYear,setSlotYear]=useState(""); const [slotSection,setSlotSection]=useState(""); const [slotSubject,setSlotSubject]=useState(""); const [slotFaculty,setSlotFaculty]=useState(""); const [slotDay,setSlotDay]=useState("1"); const [slotPeriod,setSlotPeriod]=useState("1"); const [slotStart,setSlotStart]=useState("09:00"); const [slotEnd,setSlotEnd]=useState("09:50"); const [slotRoom,setSlotRoom]=useState("");
  const [newSubjectProgram,setNewSubjectProgram]=useState(""); const [newSubjectCode,setNewSubjectCode]=useState(""); const [newSubjectName,setNewSubjectName]=useState(""); const [newSubjectCredits,setNewSubjectCredits]=useState("3"); const [newSubjectType,setNewSubjectType]=useState("theory");
  const [assignmentFacultyId,setAssignmentFacultyId]=useState(""); const [assignmentSubjectId,setAssignmentSubjectId]=useState(""); const [assignmentSectionId,setAssignmentSectionId]=useState(""); const [assignmentYearId,setAssignmentYearId]=useState(""); const [assignmentRole,setAssignmentRole]=useState("subject_faculty");
  const [faculty,setFaculty]=useState<Faculty[]>([]); const [eligibleUsers,setEligibleUsers]=useState<EligibleUser[]>([]); const [heads,setHeads]=useState<Record<string,Head>>({});
  const [userId,setUserId]=useState(""); const [employeeNumber,setEmployeeNumber]=useState("");
  const [designation,setDesignation]=useState("Assistant Professor"); const [specialization,setSpecialization]=useState("");
  const [departmentId,setDepartmentId]=useState(""); const [hodProfileId,setHodProfileId]=useState(""); const [startsOn,setStartsOn]=useState(new Date().toISOString().slice(0,10));
  const [busy,setBusy]=useState(false); const [error,setError]=useState(""); const [notice,setNotice]=useState("");

  async function request(path:string,method="GET",body?:unknown){
    const response=await fetch(`${API}/api/v1/institutions/${institutionId}/${path}`,{method,headers:{Authorization:`Bearer ${token}`,...(body?{"Content-Type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{}),cache:"no-store"});
    const data=await response.json().catch(()=>({})); if(!response.ok) throw new Error(data.detail||"Request failed."); return data;
  }
  async function loadData(id:string,auth:string){
    const base=`${API}/api/v1/institutions/${id}`; const headers={Authorization:`Bearer ${auth}`};
    const [d,f,u,s,y,sec,p,t]=await Promise.all([
      fetch(`${base}/academic-structure/departments`,{headers,cache:"no-store"}),
      fetch(`${base}/faculty`,{headers,cache:"no-store"}),
      fetch(`${base}/eligible-faculty-users`,{headers,cache:"no-store"}),
      fetch(`${base}/academic-structure/subjects`,{headers,cache:"no-store"}),
      fetch(`${base}/academic-structure/academic-years`,{headers,cache:"no-store"}),
      fetch(`${base}/academic-structure/sections`,{headers,cache:"no-store"}),
      fetch(`${base}/academic-structure/programs`,{headers,cache:"no-store"}),
      fetch(`${API}/api/v1/institutions/${id}/timetable/slots`,{headers,cache:"no-store"}),
    ]);
    const dj=await d.json(); const fj=await f.json(); const uj=await u.json();
    const sj=await s.json(); const yj=await y.json(); const secj=await sec.json(); const pj=await p.json(); const tj=await t.json();
    if(!d.ok) throw new Error(dj.detail||"Could not load departments.");
    if(!f.ok) throw new Error(fj.detail||"Could not load faculty profiles.");
    if(!u.ok) throw new Error(uj.detail||"Could not load eligible faculty accounts.");
    if(!s.ok) throw new Error(sj.detail||"Could not load subjects.");
    if(!y.ok) throw new Error(yj.detail||"Could not load academic years.");
    if(!sec.ok) throw new Error(secj.detail||"Could not load sections.");
    if(!p.ok) throw new Error(pj.detail||"Could not load programs.");
    if(!t.ok) throw new Error(tj.detail||"Could not load timetable.");
    setDepartments(dj);setFaculty(fj);setEligibleUsers(uj);setSubjects(sj);setAcademicYears(yj);setSections(secj);setPrograms(pj);setTimetableSlots(tj);
    const headRows=await Promise.all(dj.map(async (dep:Department)=>{
      const response=await fetch(`${base}/departments/${dep.id}/head`,{headers,cache:"no-store"});
      if(!response.ok) return [dep.id,null] as const;
      return [dep.id,await response.json()] as const;
    }));
    setHeads(Object.fromEntries(headRows));
  }
  async function signIn(event:FormEvent<HTMLFormElement>){
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try{
      const response=await fetch(`${API}/api/v1/auth/login`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password})});
      const auth=await response.json();if(!response.ok)throw new Error(auth.detail||"Sign-in failed.");
      const ar=await fetch(`${API}/api/v1/auth/me/access`,{headers:{Authorization:`Bearer ${auth.access_token}`},cache:"no-store"});
      const ad=await ar.json();if(!ar.ok)throw new Error(ad.detail||"Could not verify institution access.");
      const allowed=(ad.items||[]).filter((x:Access)=>["chairman","principal","institution_admin"].includes(x.role));
      if(!allowed.length)throw new Error("Only a Chairman, Principal or institution administrator can manage faculty and HOD assignments.");
      setToken(auth.access_token);setAccess(allowed);setInstitutionId(allowed[0].institution_id);
      await loadData(allowed[0].institution_id,auth.access_token);setNotice("Institution permissions verified. Faculty and department records loaded.");
    }catch(err){setError(err instanceof Error?err.message:"Unable to connect.");setToken("");setAccess([]);}
    finally{setBusy(false);}
  }
  async function createFaculty(event:FormEvent<HTMLFormElement>){
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try{await request("faculty","POST",{user_id:userId.trim(),employee_number:employeeNumber,designation,specialization:specialization||null});await loadData(institutionId,token);setUserId("");setEmployeeNumber("");setSpecialization("");setNotice("Faculty profile created.");}
    catch(err){setError(err instanceof Error?err.message:"Could not create profile.");}finally{setBusy(false);}
  }
  async function createSubject(event:FormEvent<HTMLFormElement>){
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try{
      await fetch(`${API}/api/v1/institutions/${institutionId}/academic-structure/subjects`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({program_id:newSubjectProgram,code:newSubjectCode,name:newSubjectName,credits:newSubjectCredits,subject_type:newSubjectType})}).then(async response=>{const data=await response.json().catch(()=>({}));if(!response.ok)throw new Error(data.detail||"Could not create subject.");return data;});
      await loadData(institutionId,token);setNewSubjectCode("");setNewSubjectName("");setNotice("Subject added to the institution catalog.");
    }catch(err){setError(err instanceof Error?err.message:"Could not create subject.");}
    finally{setBusy(false);}
  }
  async function createTimetableSlot(event:FormEvent<HTMLFormElement>){
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try{
      const response=await fetch(`${API}/api/v1/institutions/${institutionId}/timetable/slots`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({academic_year_id:slotYear,section_id:slotSection,subject_id:slotSubject,faculty_profile_id:slotFaculty,day_of_week:Number(slotDay),period_number:Number(slotPeriod),starts_at:slotStart,ends_at:slotEnd,room_name:slotRoom||null})});
      const data=await response.json().catch(()=>({}));if(!response.ok)throw new Error(data.detail||"Could not schedule period.");
      await loadData(institutionId,token);setNotice("Timetable period scheduled. Section, faculty and room clashes were checked.");
    }catch(err){setError(err instanceof Error?err.message:"Could not schedule period.");}
    finally{setBusy(false);}
  }
  async function cancelTimetableSlot(id:string){
    setBusy(true);setError("");setNotice("");
    try{const response=await fetch(`${API}/api/v1/institutions/${institutionId}/timetable/slots/${id}/cancel`,{method:"POST",headers:{Authorization:`Bearer ${token}`}});const data=await response.json().catch(()=>({}));if(!response.ok)throw new Error(data.detail||"Could not cancel period.");await loadData(institutionId,token);setNotice("Timetable period cancelled; its history is preserved.");}
    catch(err){setError(err instanceof Error?err.message:"Could not cancel period.");}finally{setBusy(false);}
  }
  async function assignFaculty(event:FormEvent<HTMLFormElement>){
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try{
      await request("faculty-assignments","POST",{faculty_profile_id:assignmentFacultyId,subject_id:assignmentSubjectId,section_id:assignmentSectionId,academic_year_id:assignmentYearId,assignment_role:assignmentRole});
      setNotice("Faculty teaching assignment created.");
      setAssignmentFacultyId("");setAssignmentSubjectId("");setAssignmentSectionId("");
    }catch(err){setError(err instanceof Error?err.message:"Could not assign faculty.");}
    finally{setBusy(false);}
  }
  async function assignHead(event:FormEvent<HTMLFormElement>){
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try{await request(`departments/${departmentId}/head`,"POST",{faculty_profile_id:hodProfileId,starts_on:startsOn});await loadData(institutionId,token);setNotice("HOD assigned to the department.");}
    catch(err){setError(err instanceof Error?err.message:"Could not assign HOD.");}finally{setBusy(false);}
  }
  async function endHead(id:string){
    setBusy(true);setError("");setNotice("");
    try{await request(`departments/${id}/head/end`,"POST");await loadData(institutionId,token);setNotice("HOD assignment ended. Previous assignment history is preserved.");}
    catch(err){setError(err instanceof Error?err.message:"Could not end assignment.");}finally{setBusy(false);}
  }
  const currentAccess=access.find(x=>x.institution_id===institutionId);
  return <main className="setup-shell">
    <header className="setup-header"><a className="setup-brand" href="/"><span className="setup-mark">M</span><span><strong>MEDHOS</strong><small>ACADEMIC STAFF INTELLIGENCE</small></span></a><div className="setup-slogan">People | Process | AI | Campuses — A Brighter Tomorrow</div></header>
    <section className="setup-hero"><div className="setup-eyebrow">404 ENGINEERS · FACULTY & DEPARTMENT MANAGEMENT</div><h1>Shape your academic<br/><span>leadership team.</span></h1><p>Create faculty profiles, map them to verified institution identities, and assign HOD leadership to departments with a traceable assignment history.</p></section>
    <section className="setup-card staff-admin-card">
      {error&&<div className="setup-alert error" role="alert">{error}</div>}{notice&&<div className="setup-alert" role="status">{notice}</div>}
      {!token?<form className="setup-form" onSubmit={signIn}><div><div className="setup-eyebrow">SECURE ADMIN ACCESS</div><h2>Sign in to academic staff management</h2><p>Use your approved Chairman, Principal or institution administrator account.</p></div><label>Work email<input type="email" required value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Password<input type="password" required value={password} onChange={e=>setPassword(e.target.value)}/></label><button className="setup-primary" disabled={busy}>{busy?"Verifying…":"Open academic staff workspace ↗"}</button></form>:<>
        <div className="staff-workspace-top"><div><div className="setup-eyebrow">VERIFIED INSTITUTION</div><h2>{currentAccess?.institution_name}</h2><p>Access role: {currentAccess?.role}</p></div><button className="setup-secondary" onClick={()=>{setToken("");setPassword("");setAccess([]);}}>Sign out</button></div>
        {access.length>1&&<label className="staff-institution-select">Institution<select value={institutionId} onChange={async e=>{setInstitutionId(e.target.value);setBusy(true);try{await loadData(e.target.value,token);}catch(err){setError(err instanceof Error?err.message:"Load failed.");}finally{setBusy(false);}}}>{access.map(x=><option key={x.institution_id} value={x.institution_id}>{x.institution_name} · {x.role}</option>)}</select></label>}
        <form className="setup-form staff-invite-form" onSubmit={createFaculty}><div><div className="setup-eyebrow">FACULTY DIRECTORY</div><h2>Create a faculty profile</h2><p>First invite the person through Staff Management and have them accept. Their verified Faculty/HOD account will appear in this selector automatically.</p></div><label>Verified faculty account<select required value={userId} onChange={e=>setUserId(e.target.value)}><option value="">Select an invited Faculty/HOD account</option>{eligibleUsers.filter(x=>!faculty.some(p=>p.user_id===x.user_id)).map(x=><option key={x.user_id} value={x.user_id}>{x.full_name} · {x.email} · {x.role.toUpperCase()}</option>)}</select></label><label>Employee number<input required value={employeeNumber} onChange={e=>setEmployeeNumber(e.target.value.toUpperCase())} placeholder="FAC-001"/></label><label>Designation<input value={designation} onChange={e=>setDesignation(e.target.value)}/></label><label>Specialization<input value={specialization} onChange={e=>setSpecialization(e.target.value)} placeholder="Artificial Intelligence"/></label><button className="setup-primary" disabled={busy}>Create faculty profile ↗</button></form>
        <div className="staff-invitation-list"><div className="staff-list-heading"><div><div className="setup-eyebrow">FACULTY DIRECTORY</div><h2>Registered faculty</h2></div><button className="setup-secondary" disabled={busy} onClick={()=>loadData(institutionId,token).catch(e=>setError(e.message))}>Refresh</button></div>
          {faculty.length?faculty.map(x=><article className="staff-invitation-row" key={x.id}><div><strong>{x.employee_number} · {x.designation||"Faculty"}</strong><span>Profile ID: {x.id} · User: {x.user_id}</span></div><small>{x.status}</small></article>):<p className="staff-empty">No faculty profiles created yet.</p>}
        </div>
        <form className="setup-form staff-invite-form" onSubmit={createSubject}><div><div className="setup-eyebrow">ACADEMIC CATALOG</div><h2>Create a subject</h2><p>Build the institution's subject catalog before allocating teaching workload.</p></div>
          <label>Program<select required value={newSubjectProgram} onChange={e=>setNewSubjectProgram(e.target.value)}><option value="">Select program</option>{programs.map(x=><option key={x.id} value={x.id}>{x.code} · {x.name}</option>)}</select></label>
          <label>Subject code<input required minLength={2} maxLength={40} value={newSubjectCode} onChange={e=>setNewSubjectCode(e.target.value.toUpperCase())} placeholder="CS401"/></label>
          <label>Subject name<input required minLength={2} maxLength={180} value={newSubjectName} onChange={e=>setNewSubjectName(e.target.value)} placeholder="Compiler Design"/></label>
          <label>Credits<input type="number" min="0" max="99.9" step="0.1" required value={newSubjectCredits} onChange={e=>setNewSubjectCredits(e.target.value)}/></label>
          <label>Subject type<select value={newSubjectType} onChange={e=>setNewSubjectType(e.target.value)}><option value="theory">Theory</option><option value="practical">Practical</option><option value="lab">Laboratory</option><option value="project">Project</option><option value="elective">Elective</option></select></label>
          <button className="setup-primary" disabled={busy||!programs.length}>Add subject ↗</button>
          <div className="staff-empty">{subjects.length} subjects currently registered in this institution.</div>
        </form>
        <form className="setup-form staff-invite-form" onSubmit={assignFaculty}><div><div className="setup-eyebrow">TEACHING WORKLOAD</div><h2>Assign faculty to a subject & section</h2><p>Teaching assignments are institution-scoped and recorded against a specific academic year.</p></div>
          <label>Faculty<select required value={assignmentFacultyId} onChange={e=>setAssignmentFacultyId(e.target.value)}><option value="">Select faculty</option>{faculty.map(x=><option key={x.id} value={x.id}>{x.employee_number} · {x.designation||"Faculty"}</option>)}</select></label>
          <label>Subject<select required value={assignmentSubjectId} onChange={e=>setAssignmentSubjectId(e.target.value)}><option value="">Select subject</option>{subjects.map(x=><option key={x.id} value={x.id}>{x.code} · {x.name}</option>)}</select></label>
          <label>Section<select required value={assignmentSectionId} onChange={e=>setAssignmentSectionId(e.target.value)}><option value="">Select section</option>{sections.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
          <label>Academic year<select required value={assignmentYearId} onChange={e=>setAssignmentYearId(e.target.value)}><option value="">Select academic year</option>{academicYears.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
          <label>Assignment type<select value={assignmentRole} onChange={e=>setAssignmentRole(e.target.value)}><option value="subject_faculty">Subject faculty</option><option value="lab_faculty">Lab faculty</option><option value="class_in_charge">Class in-charge</option></select></label>
          <button className="setup-primary" disabled={busy||!faculty.length||!subjects.length||!sections.length||!academicYears.length}>Save teaching assignment ↗</button>
        </form>
        <form className="setup-form staff-invite-form" onSubmit={createTimetableSlot}><div><div className="setup-eyebrow">TIMETABLE INTELLIGENCE</div><h2>Schedule a class period</h2><p>MEDHOS checks the selected section, faculty member and room for overlapping scheduled classes.</p></div>
          <label>Academic year<select required value={slotYear} onChange={e=>setSlotYear(e.target.value)}><option value="">Select academic year</option>{academicYears.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
          <label>Section<select required value={slotSection} onChange={e=>setSlotSection(e.target.value)}><option value="">Select section</option>{sections.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
          <label>Subject<select required value={slotSubject} onChange={e=>setSlotSubject(e.target.value)}><option value="">Select subject</option>{subjects.map(x=><option key={x.id} value={x.id}>{x.code} · {x.name}</option>)}</select></label>
          <label>Faculty<select required value={slotFaculty} onChange={e=>setSlotFaculty(e.target.value)}><option value="">Select faculty</option>{faculty.map(x=><option key={x.id} value={x.id}>{x.employee_number} · {x.designation||"Faculty"}</option>)}</select></label>
          <label>Day<select value={slotDay} onChange={e=>setSlotDay(e.target.value)}>{["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"].map((x,i)=><option key={x} value={String(i+1)}>{x}</option>)}</select></label>
          <label>Period number<input type="number" min="1" max="20" required value={slotPeriod} onChange={e=>setSlotPeriod(e.target.value)}/></label>
          <label>Starts at<input type="time" required value={slotStart} onChange={e=>setSlotStart(e.target.value)}/></label>
          <label>Ends at<input type="time" required value={slotEnd} onChange={e=>setSlotEnd(e.target.value)}/></label>
          <label>Room / lab<input value={slotRoom} onChange={e=>setSlotRoom(e.target.value)} placeholder="C-201 / AI Lab"/></label>
          <button className="setup-primary" disabled={busy||!academicYears.length||!sections.length||!subjects.length||!faculty.length}>Schedule period ↗</button>
        </form>
        <div className="staff-invitation-list"><div className="staff-list-heading"><div><div className="setup-eyebrow">WEEKLY TIMETABLE</div><h2>Scheduled periods</h2></div></div>
          {timetableSlots.length?timetableSlots.map(slot=><article className="staff-invitation-row" key={slot.id}><div><strong>{["","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"][slot.day_of_week]} · Period {slot.period_number} · {slot.starts_at.slice(0,5)}–{slot.ends_at.slice(0,5)}</strong><span>{subjects.find(x=>x.id===slot.subject_id)?.name||"Subject"} · {sections.find(x=>x.id===slot.section_id)?.name||"Section"} · {faculty.find(x=>x.id===slot.faculty_profile_id)?.employee_number||"Faculty"} · {slot.room_name||"Room not set"}</span></div>{slot.status==="scheduled"?<button className="setup-secondary" disabled={busy} onClick={()=>cancelTimetableSlot(slot.id)}>Cancel</button>:<small>{slot.status}</small>}</article>):<p className="staff-empty">No timetable periods scheduled yet.</p>}
        </div>
        <form className="setup-form staff-invite-form" onSubmit={assignHead}><div><div className="setup-eyebrow">DEPARTMENT LEADERSHIP</div><h2>Assign a Head of Department</h2><p>Only an active HOD membership with a faculty profile in this institution can be assigned. One active HOD is allowed per department.</p></div><label>Department<select required value={departmentId} onChange={e=>setDepartmentId(e.target.value)}><option value="">Select department</option>{departments.map(x=><option key={x.id} value={x.id}>{x.code} · {x.name}</option>)}</select></label><label>HOD faculty profile<select required value={hodProfileId} onChange={e=>setHodProfileId(e.target.value)}><option value="">Select HOD profile</option>{faculty.map(x=><option key={x.id} value={x.id}>{x.employee_number} · {x.designation||"Faculty"}</option>)}</select></label><label>Assignment start date<input type="date" required value={startsOn} onChange={e=>setStartsOn(e.target.value)}/></label><button className="setup-primary" disabled={busy||!departments.length||!faculty.length}>Assign HOD ↗</button></form>
        <div className="staff-invitation-list"><div className="staff-list-heading"><div><div className="setup-eyebrow">CURRENT LEADERSHIP</div><h2>Department HOD assignments</h2></div></div>{departments.map(dep=>{const head=heads[dep.id];const profile=faculty.find(x=>x.id===head?.faculty_profile_id);return <article className="staff-invitation-row" key={dep.id}><div><strong>{dep.code} · {dep.name}</strong><span>{profile?profile.employee_number+" · "+(profile.designation||"HOD"):"No active HOD assigned"}</span></div>{head&&<div className="staff-invitation-actions"><small>Since {head.starts_on}</small><button className="setup-secondary" disabled={busy} onClick={()=>endHead(dep.id)}>End assignment</button></div>}</article>})}</div>
      </>}
    </section>
    <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
  </main>;
}
