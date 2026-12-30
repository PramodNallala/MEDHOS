"use client";

import { useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";
type Institution = { id: string; name: string; slug: string; city: string | null; state: string | null; country: string | null; logo_url: string | null };
type PlatformAuditEvent = { id:string; institution_name:string; action:string; resource_type:string; reason?:string|null; created_at:string };
type PlatformSecurityEvent = { id:string; event_type:string; outcome:"success"|"failure"; reason?:string|null; created_at:string };
type PlatformSecurityRisk = { failed_logins_24h:number; failed_logins_15m:number; unknown_account_failures_24h:number; alert_threshold:number; alert_active:boolean; latest_failure_at:string|null };
type SecurityIncident = {id:string;title:string;summary:string;severity:"low"|"medium"|"high"|"critical";status:"open"|"investigating"|"resolved";investigation_notes:string|null;resolution:string|null;created_at:string;updated_at:string};
type SecurityEvidence = {id:string;incident_id:string;evidence_type:string;description:string;source_reference:string|null;sha256_digest:string|null;created_at:string};
type ServiceHealthItem = { status:"healthy"|"unavailable"; detail:string };
type PlatformHealth = { status:"healthy"|"degraded"; checked_at:string; services:Record<string,ServiceHealthItem> };
type PlatformUser = { id:string; email:string; full_name:string; status:string; created_at:string };
type PlatformInstitution = { id:string; name:string; slug:string; status:string; city:string|null; state:string|null; country:string|null; created_at:string; active_memberships:number };
type PlatformOverview = { institutions_total: number; institutions_active: number; institutions_pending: number; institutions_rejected: number; users_total: number; users_active: number; active_memberships: number };

export default function AdminDashboardPage() {
  const [email,setEmail]=useState("");
  const [password,setPassword]=useState("");
  const [token,setToken]=useState("");
  const [queue,setQueue]=useState<Institution[]>([]);
  const [overview,setOverview]=useState<PlatformOverview|null>(null);
  const [auditEvents,setAuditEvents]=useState<PlatformAuditEvent[]>([]);
  const [securityEvents,setSecurityEvents]=useState<PlatformSecurityEvent[]>([]);
  const [securityRisk,setSecurityRisk]=useState<PlatformSecurityRisk|null>(null);
  const [incidents,setIncidents]=useState<SecurityIncident[]>([]);
  const [incidentEvidence,setIncidentEvidence]=useState<Record<string,SecurityEvidence[]>>({});
  const [incidentTitle,setIncidentTitle]=useState("");
  const [incidentSummary,setIncidentSummary]=useState("");
  const [incidentSeverity,setIncidentSeverity]=useState<SecurityIncident["severity"]>("medium");
  const [platformHealth,setPlatformHealth]=useState<PlatformHealth|null>(null);
  const [platformUsers,setPlatformUsers]=useState<PlatformUser[]>([]);
  const [platformInstitutions,setPlatformInstitutions]=useState<PlatformInstitution[]>([]);
  const [institutionSearch,setInstitutionSearch]=useState("");
  const [institutionStatusFilter,setInstitutionStatusFilter]=useState("");
  const [userSearch,setUserSearch]=useState("");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [notice,setNotice]=useState("");

  async function loadOverview(accessToken:string) {
    const response=await fetch(`${API}/api/v1/institutions/platform-overview`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();
    if(!response.ok) throw new Error(result.detail||"Unable to load platform overview.");
    setOverview(result);
  }

  async function loadAuditEvents(accessToken:string) {
    const response=await fetch(`${API}/api/v1/platform/audit-events?limit=25`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();
    if(!response.ok) throw new Error(result.detail||"Unable to load platform audit events.");
    setAuditEvents(result);
  }

  async function loadSecurityEvents(accessToken:string) {
    const response=await fetch(`${API}/api/v1/platform/security-events?limit=25`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();
    if(!response.ok) throw new Error(result.detail||"Unable to load platform security events.");
    setSecurityEvents(result);
  }

  async function loadSecurityRisk(accessToken:string) {
    const response=await fetch(`${API}/api/v1/platform/security-risk`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();if(!response.ok)throw new Error(result.detail||"Unable to load security risk indicators.");setSecurityRisk(result);
  }

  async function loadIncidents(accessToken:string) {
    const response=await fetch(`${API}/api/v1/platform/security-incidents?limit=50`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();if(!response.ok)throw new Error(result.detail||"Unable to load security incidents.");setIncidents(result);
  }

  async function addIncidentEvidence(incident:SecurityIncident) {
    const description=window.prompt("Describe the evidence (do not paste passwords, tokens or private personal data):");if(description===null||description.trim().length<8)return;
    const evidenceType=window.prompt("Evidence type: audit_record, log_excerpt, screenshot_reference, configuration, or other","log_excerpt");if(evidenceType===null)return;
    if(!["audit_record","log_excerpt","screenshot_reference","configuration","other"].includes(evidenceType)){setError("Unsupported evidence type.");return;}
    const sourceReference=window.prompt("Optional safe source reference (leave blank if none):");if(sourceReference===null)return;
    const digest=window.prompt("Optional SHA-256 digest (64 hexadecimal characters), or leave blank:");if(digest===null)return;
    setBusy(true);setError("");setNotice("");
    try{const response=await fetch(`${API}/api/v1/platform/security-incidents/${incident.id}/evidence`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({evidence_type:evidenceType,description,source_reference:sourceReference||null,sha256_digest:digest||null})});const result=await response.json();if(!response.ok)throw new Error(result.detail||"Evidence could not be recorded.");setIncidentEvidence(items=>({...items,[incident.id]:[...(items[incident.id]||[]),result]}));setNotice("Evidence metadata recorded. The original file is not uploaded or stored by this feature.");}
    catch(err){setError(err instanceof Error?err.message:"Evidence could not be recorded.");}finally{setBusy(false);}
  }

  async function loadIncidentEvidence(incidentId:string) {
    const response=await fetch(`${API}/api/v1/platform/security-incidents/${incidentId}/evidence`,{headers:{Authorization:`Bearer ${token}`},cache:"no-store"});const result=await response.json();if(!response.ok)throw new Error(result.detail||"Evidence could not be loaded.");setIncidentEvidence(items=>({...items,[incidentId]:result}));
  }

  async function createIncident(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try {const response=await fetch(`${API}/api/v1/platform/security-incidents`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({title:incidentTitle,summary:incidentSummary,severity:incidentSeverity})});const result=await response.json();if(!response.ok)throw new Error(result.detail||"Incident creation failed.");setIncidents(items=>[result,...items]);setIncidentTitle("");setIncidentSummary("");setIncidentSeverity("medium");setNotice("Security incident case created.");}
    catch(err){setError(err instanceof Error?err.message:"Incident creation failed.");}finally{setBusy(false);}
  }

  async function updateIncident(incident:SecurityIncident,changes:Partial<SecurityIncident>) {
    let payload={...changes};
    if(changes.status==="resolved"&&!incident.resolution){const resolution=window.prompt("Enter the resolution summary (minimum 5 characters):");if(resolution===null)return;payload={...payload,resolution};}
    if(changes.investigation_notes===undefined&&changes.status==="investigating"){const notes=window.prompt("Add investigation notes (minimum 3 characters):");if(notes===null)return;payload={...payload,investigation_notes:notes};}
    setBusy(true);setError("");setNotice("");
    try{const response=await fetch(`${API}/api/v1/platform/security-incidents/${incident.id}`,{method:"PATCH",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify(payload)});const result=await response.json();if(!response.ok)throw new Error(result.detail||"Incident update failed.");setIncidents(items=>items.map(item=>item.id===incident.id?result:item));setNotice("Incident case updated.");}
    catch(err){setError(err instanceof Error?err.message:"Incident update failed.");}finally{setBusy(false);}
  }

  async function loadPlatformHealth(accessToken:string) {
    const response=await fetch(`${API}/api/v1/platform/health`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();
    if(!response.ok) throw new Error(result.detail||"Unable to load platform health.");
    setPlatformHealth(result);
  }

  async function loadPlatformUsers(accessToken:string,search=userSearch) {
    const params=new URLSearchParams({limit:"50"});if(search.trim())params.set("search",search.trim());
    const response=await fetch(`${API}/api/v1/platform/users?${params.toString()}`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();if(!response.ok)throw new Error(result.detail||"Unable to load platform users.");setPlatformUsers(result);
  }

  async function changeUserStatus(userId:string,status:"active"|"suspended") {
    const reason=window.prompt(`Reason for ${status==="suspended"?"suspending":"reactivating"} this account (minimum 5 characters):`);
    if(reason===null)return;
    setBusy(true);setError("");setNotice("");
    try {
      const response=await fetch(`${API}/api/v1/platform/users/${userId}/status`,{method:"PATCH",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({status,reason})});
      const result=await response.json();if(!response.ok)throw new Error(result.detail||"Account status update failed.");
      setPlatformUsers(items=>items.map(item=>item.id===userId?result:item));setNotice(`Account ${status==="suspended"?"suspended":"reactivated"} successfully.`);await loadOverview(token);
    } catch(err) {setError(err instanceof Error?err.message:"Account status update failed.");} finally {setBusy(false);}
  }

  async function loadPlatformInstitutions(accessToken:string,search=institutionSearch) {
    const params=new URLSearchParams({limit:"50"});if(search.trim())params.set("search",search.trim());if(institutionStatusFilter)params.set("status",institutionStatusFilter);
    const response=await fetch(`${API}/api/v1/platform/institutions?${params.toString()}`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();if(!response.ok)throw new Error(result.detail||"Unable to load institutions.");setPlatformInstitutions(result);
  }

  async function changeInstitutionStatus(institutionId:string,status:"active"|"suspended") {
    const institution=platformInstitutions.find(item=>item.id===institutionId);
    const reason=window.prompt(`Reason for ${status==="suspended"?"suspending":"reactivating"} ${institution?.name||"this institution"} (minimum 5 characters):`);
    if(reason===null)return;
    setBusy(true);setError("");setNotice("");
    try {
      const response=await fetch(`${API}/api/v1/platform/institutions/${institutionId}/status`,{method:"PATCH",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({status,reason})});
      const result=await response.json();if(!response.ok)throw new Error(result.detail||"Institution status update failed.");
      setPlatformInstitutions(items=>items.map(item=>item.id===institutionId?result:item));
      setNotice(`Institution ${status==="suspended"?"suspended":"reactivated"} successfully. Existing memberships were preserved.`);
      await loadOverview(token);await loadAuditEvents(token);
    } catch(err) {setError(err instanceof Error?err.message:"Institution status update failed.");} finally {setBusy(false);}
  }

  async function loadQueue(accessToken:string) {
    const response=await fetch(`${API}/api/v1/institutions/pending-review`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();
    if(!response.ok) throw new Error(result.detail||"Platform administrator access was denied.");
    setQueue(result);
  }

  async function login(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();setBusy(true);setError("");setNotice("");
    try {
      const response=await fetch(`${API}/api/v1/auth/login`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password})});
      const result=await response.json();
      if(!response.ok) throw new Error(result.detail||"Sign-in failed.");
      await Promise.all([loadQueue(result.access_token),loadOverview(result.access_token),loadAuditEvents(result.access_token),loadSecurityEvents(result.access_token),loadSecurityRisk(result.access_token),loadIncidents(result.access_token),loadPlatformHealth(result.access_token),loadPlatformUsers(result.access_token,""),loadPlatformInstitutions(result.access_token,"")]);
      setToken(result.access_token);
    } catch(err) {setToken("");setQueue([]);setOverview(null);setAuditEvents([]);setSecurityEvents([]);setSecurityRisk(null);setIncidents([]);setIncidentEvidence({});setPlatformHealth(null);setPlatformUsers([]);setPlatformInstitutions([]);setError(err instanceof Error?err.message:"Unable to sign in.");}
    finally {setBusy(false);}
  }

  async function review(institutionId:string,decision:"approve"|"reject") {
    setBusy(true);setError("");setNotice("");
    try {
      const response=await fetch(`${API}/api/v1/institutions/${institutionId}/review`,{method:"POST",headers:{Authorization:`Bearer ${token}`,"Content-Type":"application/json"},body:JSON.stringify({decision,reason:decision==="approve"?"Approved through MEDHOS platform administration.":"Rejected through MEDHOS platform administration."})});
      const result=await response.json();
      if(!response.ok) throw new Error(result.detail||"Institution review failed.");
      setQueue(items=>items.filter(item=>item.id!==institutionId));
      await loadOverview(token);
      setNotice(result.message||`Institution ${decision}d.`);
    } catch(err) {setError(err instanceof Error?err.message:"Institution review failed.");}
    finally {setBusy(false);}
  }

  function signOut(){setToken("");setPassword("");setQueue([]);setOverview(null);setAuditEvents([]);setSecurityEvents([]);setPlatformHealth(null);setPlatformUsers([]);setPlatformInstitutions([]);setNotice("");setError("");}

  return <main className="setup-shell">
    <header className="setup-header"><a className="setup-brand" href="/"><span className="setup-mark">M</span><span><strong>MEDHOS</strong><small>PLATFORM CONTROL</small></span></a><div className="setup-slogan">People | Process | AI | Campuses — A Brighter Tomorrow</div></header>
    <section className="setup-hero"><div className="setup-eyebrow">404 ENGINEERS · PLATFORM ADMINISTRATION</div><h1>Platform command.<br/><span>One trusted control plane.</span></h1><p>The Admin workspace governs MEDHOS platform operations. It is separate from institution-level Chairman and Principal workspaces.</p></section>
    <section className="setup-card">
      {!token ? <form className="setup-form" onSubmit={login}>
        <div><div className="setup-eyebrow">PLATFORM ADMINISTRATOR</div><h2>Admin sign in</h2><p>Only accounts included in the server-side platform administrator allowlist can enter this workspace.</p></div>
        <label>Admin email<input type="email" autoComplete="username" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="admin@medhos.in"/></label>
        <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)} placeholder="Enter your password"/></label>
        {error&&<div className="setup-alert error" role="alert">{error}</div>}
        <button className="setup-primary" disabled={busy}>{busy?"Verifying platform access…":"Sign in to Admin ↗"}</button>
        <a className="setup-secondary" href="/">← Back to MEDHOS</a>
      </form> : <div className="staff-workspace admin-workspace">
        <div className="staff-workspace-top"><div><div className="setup-eyebrow">GLOBAL PLATFORM SCOPE</div><h2>Admin Control Center</h2><p>Platform-level operations and institution governance.</p></div><button className="setup-secondary" onClick={signOut}>Sign out</button></div>
        {error&&<div className="setup-alert error" role="alert">{error}</div>}
        {notice&&<div className="setup-alert" role="status">{notice}</div>}
        <div className="staff-module-grid"><article className="staff-module staff-metric"><span>01</span><strong>{overview?.institutions_total ?? "—"}</strong><b>Registered institutions</b><small>{overview?.institutions_active ?? "—"} active · {overview?.institutions_pending ?? "—"} awaiting review</small></article><article className="staff-module staff-metric"><span>02</span><strong>{overview?.users_total ?? "—"}</strong><b>Global user accounts</b><small>{overview?.users_active ?? "—"} active accounts</small></article><article className="staff-module staff-metric"><span>03</span><strong>{overview?.active_memberships ?? "—"}</strong><b>Active memberships</b><small>Institution access relationships</small></article><article className="staff-module staff-metric"><span>04</span><strong>{overview?.institutions_rejected ?? "—"}</strong><b>Rejected institutions</b><small>Registration decisions recorded</small></article></div>
        <section className="staff-department-list"><div className="setup-eyebrow">GLOBAL IDENTITY GOVERNANCE</div><h3>Platform user accounts</h3><p>Search global accounts and suspend or reactivate access. Configured platform administrator accounts and your own account are protected by the API.</p><form className="admin-user-search" onSubmit={event=>{event.preventDefault();loadPlatformUsers(token).catch(err=>setError(err instanceof Error?err.message:"Unable to search accounts."));}}><input value={userSearch} onChange={event=>setUserSearch(event.target.value)} placeholder="Search by name or email" aria-label="Search platform users"/><button className="setup-secondary" disabled={busy}>Search</button></form>{platformUsers.length?platformUsers.map(user=><article className="staff-correction-item" key={user.id}><div><strong>{user.full_name}</strong><span>{user.email} · {user.status} · Joined {new Date(user.created_at).toLocaleDateString()}</span></div><div className="staff-correction-actions">{user.status==="active"?<button className="setup-secondary" disabled={busy} onClick={()=>changeUserStatus(user.id,"suspended")}>Suspend</button>:<button className="setup-primary" disabled={busy} onClick={()=>changeUserStatus(user.id,"active")}>Reactivate</button>}</div></article>):<p>No matching accounts found.</p>}</section><section className="staff-department-list"><div className="setup-eyebrow">INSTITUTION LIFECYCLE GOVERNANCE</div><h3>Institution directory</h3><p>Search registered institutions and manage approved institution access. Suspending an institution blocks institution-role authorization while preserving memberships and academic records.</p><form className="admin-user-search" onSubmit={event=>{event.preventDefault();loadPlatformInstitutions(token).catch(err=>setError(err instanceof Error?err.message:"Unable to search institutions."));}}><input value={institutionSearch} onChange={event=>setInstitutionSearch(event.target.value)} placeholder="Search institution name, slug or city" aria-label="Search institutions"/><select value={institutionStatusFilter} onChange={event=>setInstitutionStatusFilter(event.target.value)} aria-label="Filter institutions by status"><option value="">All statuses</option><option value="active">Active</option><option value="suspended">Suspended</option><option value="pending_review">Pending review</option><option value="rejected">Rejected</option></select><button className="setup-secondary" disabled={busy}>Search</button></form>{platformInstitutions.length?platformInstitutions.map(institution=><article className="staff-correction-item" key={institution.id}><div><strong>{institution.name}</strong><span>{institution.slug} · {institution.status} · {institution.active_memberships} active memberships · {[institution.city,institution.state,institution.country].filter(Boolean).join(", ")||"Location not provided"}</span></div><div className="staff-correction-actions">{institution.status==="active"?<button className="setup-secondary" disabled={busy} onClick={()=>changeInstitutionStatus(institution.id,"suspended")}>Suspend</button>:institution.status==="suspended"?<button className="setup-primary" disabled={busy} onClick={()=>changeInstitutionStatus(institution.id,"active")}>Reactivate</button>:<span className="setup-eyebrow">{institution.status.replaceAll("_"," ")}</span>}</div></article>):<p>No matching institutions found.</p>}</section><section className="staff-department-list"><div className="setup-eyebrow">INSTITUTION GOVERNANCE</div><h3>Institution review queue</h3><p>Review submitted institutions before activation. Approval activates the institution and its initial administrator membership.</p>
          {queue.length?queue.map(item=><article className="staff-correction-item" key={item.id}><div><strong>{item.name}</strong><span>{item.slug} · {[item.city,item.state,item.country].filter(Boolean).join(", ")||"Location not provided"}</span></div><div className="staff-correction-actions"><button className="setup-primary" disabled={busy} onClick={()=>review(item.id,"approve")}>Approve</button><button className="setup-secondary" disabled={busy} onClick={()=>review(item.id,"reject")}>Reject</button></div></article>):<p>No institutions are waiting for review.</p>}
        </section>
        <section className="staff-department-list"><div className="setup-eyebrow">PLATFORM AUDIT</div><h3>Recent institutional activity</h3><p>Latest recorded institution audit events. This feed contains only event summaries, not actor identifiers or sensitive metadata.</p>{auditEvents.length?auditEvents.map(event=><article className="staff-correction-item" key={event.id}><div><strong>{event.action.replaceAll("_"," ")}</strong><span>{event.institution_name} · {event.resource_type} · {new Date(event.created_at).toLocaleString()}{event.reason?` · Reason: ${event.reason}`:""}</span></div></article>):<p>No audit events have been recorded yet.</p>}</section><section className="staff-department-list"><div className="staff-workspace-top"><div><div className="setup-eyebrow">PLATFORM OPERATIONS</div><h3>Service health</h3></div><button className="setup-secondary" disabled={busy} onClick={()=>loadPlatformHealth(token).catch(err=>setError(err instanceof Error?err.message:"Health check failed."))}>Refresh checks</button></div><p>Live checks from this authenticated request. Database status is tested with a read-only query; unconfigured services are not represented as healthy.</p><div className="staff-module-grid admin-health-grid"><article className="staff-module"><span>API</span><strong>{platformHealth?.services.api?.status ?? "—"}</strong><small>{platformHealth?.services.api?.detail ?? "Health check not loaded."}</small></article><article className="staff-module"><span>DATABASE</span><strong>{platformHealth?.services.database?.status ?? "—"}</strong><small>{platformHealth?.services.database?.detail ?? "Health check not loaded."}</small></article></div><p>Overall status: <strong>{platformHealth?.status ?? "Not checked"}</strong>{platformHealth?.checked_at?` · Checked ${new Date(platformHealth.checked_at).toLocaleString()}`:""}</p></section><section className="staff-department-list"><div className="staff-workspace-top"><div><div className="setup-eyebrow">PLATFORM INCIDENT &amp; RISK CENTRE</div><h3>Sign-in risk indicators</h3></div><button className="setup-secondary" disabled={busy} onClick={()=>loadSecurityRisk(token).catch(err=>setError(err instanceof Error?err.message:"Risk check failed."))}>Refresh risk</button></div><p>Rolling failed-login counts. Five or more failures in 15 minutes raises an operational alert; this is a signal for review, not proof of an attack.</p><div className="staff-module-grid"><article className="staff-module"><span>LAST 24 HOURS</span><strong>{securityRisk?.failed_logins_24h ?? "—"}</strong><small>Failed sign-in attempts</small></article><article className="staff-module"><span>LAST 15 MINUTES</span><strong>{securityRisk?.failed_logins_15m ?? "—"}</strong><small>{securityRisk?.alert_active?"Threshold reached":"Below alert threshold"}</small></article><article className="staff-module"><span>UNKNOWN ACCOUNTS</span><strong>{securityRisk?.unknown_account_failures_24h ?? "—"}</strong><small>Failures with no matching account</small></article></div><div className="setup-alert" role="status">{securityRisk?.alert_active?"Review recommended: failed sign-ins reached the configured threshold.":"No elevated failed-login volume detected in the latest 15-minute window."}{securityRisk?.latest_failure_at?` Latest failure: ${new Date(securityRisk.latest_failure_at).toLocaleString()}`:""}</div></section><section className="staff-department-list"><div className="staff-workspace-top"><div><div className="setup-eyebrow">SECURITY INCIDENT INVESTIGATION</div><h3>Incident case register</h3></div><button className="setup-secondary" disabled={busy} onClick={()=>loadIncidents(token).catch(err=>setError(err instanceof Error?err.message:"Incident cases could not be refreshed."))}>Refresh cases</button></div><p>Create a case from a security signal, record investigation notes, assign severity and track resolution. Cases are manually opened by platform administrators; risk alerts do not automatically imply an attack.</p><form className="admin-user-search" onSubmit={createIncident}><input required minLength={5} maxLength={160} value={incidentTitle} onChange={event=>setIncidentTitle(event.target.value)} placeholder="Incident title" aria-label="Incident title"/><select value={incidentSeverity} onChange={event=>setIncidentSeverity(event.target.value as SecurityIncident["severity"])} aria-label="Incident severity"><option value="low">Low severity</option><option value="medium">Medium severity</option><option value="high">High severity</option><option value="critical">Critical severity</option></select><textarea required minLength={10} maxLength={4000} value={incidentSummary} onChange={event=>setIncidentSummary(event.target.value)} placeholder="Describe the observed signal and scope" aria-label="Incident summary"/><button className="setup-primary" disabled={busy}>Create incident case</button></form>{incidents.length?incidents.map(incident=><article className="staff-correction-item" key={incident.id}><div><strong>{incident.title} · {incident.severity.toUpperCase()} · {incident.status.replaceAll("_"," ")}</strong><span>{incident.summary}</span>{incident.investigation_notes&&<span>Investigation: {incident.investigation_notes}</span>}{incident.resolution&&<span>Resolution: {incident.resolution}</span>}<small>Updated {new Date(incident.updated_at).toLocaleString()}</small></div><div className="staff-correction-actions">{incident.status==="open"&&<button className="setup-secondary" disabled={busy} onClick={()=>updateIncident(incident,{status:"investigating"})}>Start investigation</button>}{incident.status!=="resolved"&&<button className="setup-primary" disabled={busy} onClick={()=>updateIncident(incident,{status:"resolved"})}>Resolve case</button>}{incident.status==="resolved"&&<button className="setup-secondary" disabled={busy} onClick={()=>updateIncident(incident,{status:"investigating"})}>Reopen</button>}<button className="setup-secondary" disabled={busy} onClick={()=>loadIncidentEvidence(incident.id).catch(err=>setError(err instanceof Error?err.message:"Evidence could not be loaded."))}>Load evidence</button><button className="setup-secondary" disabled={busy} onClick={()=>addIncidentEvidence(incident)}>Record evidence</button></div>{(incidentEvidence[incident.id]||[]).map(item=><div className="staff-correction-item" key={item.id}><div><strong>{item.evidence_type.replaceAll("_"," ")}</strong><span>{item.description}</span><small>{item.source_reference||"No source reference"} · {item.sha256_digest?`SHA-256 ${item.sha256_digest}`:"No digest"} · {new Date(item.created_at).toLocaleString()}</small></div></div>)}</article>):<p>No security incident cases have been created.</p>}</section><section className="staff-department-list"><div className="setup-eyebrow">SECURITY RESPONSE PLAYBOOKS</div><h3>Operational response checklist</h3><p>Use these guided steps as a starting point. Follow your institution or organization’s approved incident-response policy and preserve evidence access controls.</p><div className="staff-module-grid"><article className="staff-module"><span>01 · TRIAGE</span><b>Validate the signal</b><small>Confirm the alert window, review related audit and authentication events, and open a case only when appropriate.</small></article><article className="staff-module"><span>02 · CONTAIN</span><b>Limit ongoing exposure</b><small>Apply approved access restrictions, protect affected accounts and services, and record each authorized action.</small></article><article className="staff-module"><span>03 · INVESTIGATE</span><b>Preserve and examine</b><small>Record evidence descriptions, source references and SHA-256 digests. Store original files only in an approved secure evidence repository.</small></article><article className="staff-module"><span>04 · RECOVER</span><b>Restore and verify</b><small>Validate service integrity, confirm access restoration, document corrective actions and obtain required approvals.</small></article><article className="staff-module"><span>05 · CLOSE</span><b>Review and learn</b><small>Write a resolution summary, capture lessons learned and retain records according to the applicable retention policy.</small></article></div><div className="staff-module-grid"><article className="staff-module"><span>OPEN CASES</span><strong>{incidents.filter(item=>item.status!=="resolved").length}</strong><small>Cases requiring follow-up</small></article><article className="staff-module"><span>HIGH / CRITICAL OPEN</span><strong>{incidents.filter(item=>item.status!=="resolved"&&(item.severity==="high"||item.severity==="critical")).length}</strong><small>Elevated severity cases</small></article><article className="staff-module"><span>RESOLVED CASES</span><strong>{incidents.filter(item=>item.status==="resolved").length}</strong><small>Cases with recorded resolution</small></article></div></section><section className="staff-department-list"><div className="staff-workspace-top"><div><div className="setup-eyebrow">PLATFORM SECURITY EVENT HISTORY</div><h3>Authentication &amp; access-denied events</h3></div><button className="setup-secondary" disabled={busy} onClick={()=>loadSecurityEvents(token).catch(err=>setError(err instanceof Error?err.message:"Security events could not be refreshed."))}>Refresh events</button></div><p>Recent successful and failed sign-ins plus authenticated requests blocked by platform or institution permissions. Passwords, email addresses, tokens and IP addresses are not included in this feed.</p>{securityEvents.length?securityEvents.map(event=><article className="staff-correction-item" key={event.id}><div><strong>{event.event_type.replaceAll("_"," ")} · {event.outcome}</strong><span>{new Date(event.created_at).toLocaleString()}{event.reason?` · Reason: ${event.reason}`:""}</span></div></article>):<p>No authentication events have been recorded yet.</p>}</section><div className="setup-alert">Security incident cases are administrator-created investigation records. MEDHOS does not infer attacker identity from aggregate sign-in telemetry.</div>
      </div>}
    </section>
    <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
  </main>;
}
