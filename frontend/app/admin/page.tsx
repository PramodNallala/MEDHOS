"use client";

import { useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";
type Institution = { id: string; name: string; slug: string; city: string | null; state: string | null; country: string | null; logo_url: string | null };
type PlatformAuditEvent = { id:string; institution_name:string; action:string; resource_type:string; created_at:string };
type PlatformSecurityEvent = { id:string; event_type:string; outcome:"success"|"failure"; created_at:string };
type ServiceHealthItem = { status:"healthy"|"unavailable"; detail:string };
type PlatformHealth = { status:"healthy"|"degraded"; checked_at:string; services:Record<string,ServiceHealthItem> };
type PlatformOverview = { institutions_total: number; institutions_active: number; institutions_pending: number; institutions_rejected: number; users_total: number; users_active: number; active_memberships: number };

export default function AdminDashboardPage() {
  const [email,setEmail]=useState("");
  const [password,setPassword]=useState("");
  const [token,setToken]=useState("");
  const [queue,setQueue]=useState<Institution[]>([]);
  const [overview,setOverview]=useState<PlatformOverview|null>(null);
  const [auditEvents,setAuditEvents]=useState<PlatformAuditEvent[]>([]);
  const [securityEvents,setSecurityEvents]=useState<PlatformSecurityEvent[]>([]);
  const [platformHealth,setPlatformHealth]=useState<PlatformHealth|null>(null);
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

  async function loadPlatformHealth(accessToken:string) {
    const response=await fetch(`${API}/api/v1/platform/health`,{headers:{Authorization:`Bearer ${accessToken}`},cache:"no-store"});
    const result=await response.json();
    if(!response.ok) throw new Error(result.detail||"Unable to load platform health.");
    setPlatformHealth(result);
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
      await Promise.all([loadQueue(result.access_token),loadOverview(result.access_token),loadAuditEvents(result.access_token),loadSecurityEvents(result.access_token),loadPlatformHealth(result.access_token)]);
      setToken(result.access_token);
    } catch(err) {setToken("");setQueue([]);setOverview(null);setAuditEvents([]);setSecurityEvents([]);setPlatformHealth(null);setError(err instanceof Error?err.message:"Unable to sign in.");}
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

  function signOut(){setToken("");setPassword("");setQueue([]);setOverview(null);setAuditEvents([]);setSecurityEvents([]);setPlatformHealth(null);setNotice("");setError("");}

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
        <section className="staff-department-list"><div className="setup-eyebrow">INSTITUTION GOVERNANCE</div><h3>Institution review queue</h3><p>Review submitted institutions before activation. Approval activates the institution and its initial administrator membership.</p>
          {queue.length?queue.map(item=><article className="staff-correction-item" key={item.id}><div><strong>{item.name}</strong><span>{item.slug} · {[item.city,item.state,item.country].filter(Boolean).join(", ")||"Location not provided"}</span></div><div className="staff-correction-actions"><button className="setup-primary" disabled={busy} onClick={()=>review(item.id,"approve")}>Approve</button><button className="setup-secondary" disabled={busy} onClick={()=>review(item.id,"reject")}>Reject</button></div></article>):<p>No institutions are waiting for review.</p>}
        </section>
        <section className="staff-department-list"><div className="setup-eyebrow">PLATFORM AUDIT</div><h3>Recent institutional activity</h3><p>Latest recorded institution audit events. This feed contains only event summaries, not actor identifiers or sensitive metadata.</p>{auditEvents.length?auditEvents.map(event=><article className="staff-correction-item" key={event.id}><div><strong>{event.action.replaceAll("_"," ")}</strong><span>{event.institution_name} · {event.resource_type} · {new Date(event.created_at).toLocaleString()}</span></div></article>):<p>No audit events have been recorded yet.</p>}</section><section className="staff-department-list"><div className="staff-workspace-top"><div><div className="setup-eyebrow">PLATFORM OPERATIONS</div><h3>Service health</h3></div><button className="setup-secondary" disabled={busy} onClick={()=>loadPlatformHealth(token).catch(err=>setError(err instanceof Error?err.message:"Health check failed."))}>Refresh checks</button></div><p>Live checks from this authenticated request. Database status is tested with a read-only query; unconfigured services are not represented as healthy.</p><div className="staff-module-grid admin-health-grid"><article className="staff-module"><span>API</span><strong>{platformHealth?.services.api?.status ?? "—"}</strong><small>{platformHealth?.services.api?.detail ?? "Health check not loaded."}</small></article><article className="staff-module"><span>DATABASE</span><strong>{platformHealth?.services.database?.status ?? "—"}</strong><small>{platformHealth?.services.database?.detail ?? "Health check not loaded."}</small></article></div><p>Overall status: <strong>{platformHealth?.status ?? "Not checked"}</strong>{platformHealth?.checked_at?` · Checked ${new Date(platformHealth.checked_at).toLocaleString()}`:""}</p></section><section className="staff-department-list"><div className="setup-eyebrow">PLATFORM SECURITY</div><h3>Authentication security events</h3><p>Recent successful and failed sign-in attempts. Passwords, email addresses, tokens and IP addresses are not included in this feed.</p>{securityEvents.length?securityEvents.map(event=><article className="staff-correction-item" key={event.id}><div><strong>{event.event_type.replaceAll("_"," ")} · {event.outcome}</strong><span>{new Date(event.created_at).toLocaleString()}</span></div></article>):<p>No authentication events have been recorded yet.</p>}</section><div className="setup-alert">Security monitoring currently records login success and failure only. Access-denied telemetry, subscription controls and live infrastructure health checks remain future milestones.</div>
      </div>}
    </section>
    <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
  </main>;
}
