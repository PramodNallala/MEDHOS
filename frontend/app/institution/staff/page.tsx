"use client";

import { useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";
type Access = { institution_id: string; institution_name: string; role: string };
type Invitation = { id: string; institution_id: string; email: string; role: string; expires_at: string; accepted_at: string | null; revoked_at: string | null };

export default function StaffManagementPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [access, setAccess] = useState<Access[]>([]);
  const [institutionId, setInstitutionId] = useState("");
  const [role, setRole] = useState("faculty");
  const [inviteEmail, setInviteEmail] = useState("");
  const [invitations, setInvitations] = useState<Invitation[]>([]);
  const [createdToken, setCreatedToken] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function api(path: string, method = "GET", body?: unknown) {
    const response = await fetch(`${API}/api/v1/institutions/${institutionId}/${path}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) },
      ...(body ? { body: JSON.stringify(body) } : {}),
      cache: "no-store",
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "The request could not be completed.");
    return data;
  }

  async function connect(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API}/api/v1/auth/login`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const auth = await response.json();
      if (!response.ok) throw new Error(auth.detail || "Sign-in failed.");
      const accessResponse = await fetch(`${API}/api/v1/auth/me/access`, {
        headers: { Authorization: `Bearer ${auth.access_token}` }, cache: "no-store",
      });
      const accessData = await accessResponse.json();
      if (!accessResponse.ok) throw new Error(accessData.detail || "Unable to verify institution access.");
      const allowed = (accessData.items || []).filter((item: Access) => ["chairman", "principal", "institution_admin"].includes(item.role));
      if (!allowed.length) throw new Error("Your account does not have permission to manage staff invitations.");
      setToken(auth.access_token); setAccess(allowed); setInstitutionId(allowed[0].institution_id);
      const responseList = await fetch(`${API}/api/v1/institutions/${allowed[0].institution_id}/staff-invitations`, {
        headers: { Authorization: `Bearer ${auth.access_token}` }, cache: "no-store",
      });
      const list = await responseList.json();
      if (!responseList.ok) throw new Error(list.detail || "Unable to load staff invitations.");
      setInvitations(list); setNotice("Institution role verified. You can now invite eligible staff.");
    } catch (err) { setToken(""); setAccess([]); setError(err instanceof Error ? err.message : "Unable to connect."); }
    finally { setBusy(false); }
  }

  async function refresh() {
    const rows = await api("staff-invitations");
    setInvitations(rows);
  }

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice(""); setCreatedToken("");
    try {
      const result = await api("staff-invitations", "POST", { email: inviteEmail, role });
      setCreatedToken(result.invitation_token);
      setInviteEmail("");
      await refresh();
      setNotice("Invitation created. The token is shown once below; deliver it securely to the invited person.");
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to create invitation."); }
    finally { setBusy(false); }
  }

  async function revoke(id: string) {
    setBusy(true); setError(""); setNotice("");
    try { await api(`staff-invitations/${id}/revoke`, "POST"); await refresh(); setNotice("Invitation revoked."); }
    catch (err) { setError(err instanceof Error ? err.message : "Unable to revoke invitation."); }
    finally { setBusy(false); }
  }

  function signOut() {
    setToken(""); setPassword(""); setAccess([]); setInvitations([]); setCreatedToken(""); setNotice(""); setError("");
  }

  const institution = access.find(item => item.institution_id === institutionId);

  return <main className="setup-shell">
    <header className="setup-header">
      <a className="setup-brand" href="/"><span className="setup-mark">M</span><span><strong>MEDHOS</strong><small>STAFF INTELLIGENCE</small></span></a>
      <div className="setup-slogan">People | Process | AI | Campuses — A Brighter Tomorrow</div>
    </header>
    <section className="setup-hero">
      <div className="setup-eyebrow">404 ENGINEERS · STAFF MANAGEMENT</div>
      <h1>Build your campus<br /><span>leadership team.</span></h1>
      <p>Invite Faculty, HOD and Principal accounts through expiring, single-use invitations tied to verified institution access.</p>
    </section>
    <section className="setup-card staff-admin-card">
      {error && <div className="setup-alert error" role="alert">{error}</div>}
      {notice && <div className="setup-alert" role="status">{notice}</div>}
      {!token ? <form className="setup-form" onSubmit={connect}>
        <div><div className="setup-eyebrow">SECURE ADMIN ACCESS</div><h2>Sign in to manage staff</h2><p>Use an active Chairman, Principal or institution administrator account.</p></div>
        <label>Work email<input type="email" required value={email} onChange={e => setEmail(e.target.value)} autoComplete="username" /></label>
        <label>Password<input type="password" required value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" /></label>
        <button className="setup-primary" disabled={busy}>{busy ? "Verifying access…" : "Open staff management ↗"}</button>
      </form> : <>
        <div className="staff-workspace-top"><div><div className="setup-eyebrow">VERIFIED INSTITUTION</div><h2>{institution?.institution_name || "Staff management"}</h2><p>Your role: {institution?.role}</p></div><button type="button" className="setup-secondary" onClick={signOut}>Sign out</button></div>
        {access.length > 1 && <label className="staff-institution-select">Institution<select value={institutionId} onChange={async e => { setInstitutionId(e.target.value); setCreatedToken(""); setError(""); }}>{access.map(item => <option key={item.institution_id} value={item.institution_id}>{item.institution_name} · {item.role}</option>)}</select></label>}
        <form className="setup-form staff-invite-form" onSubmit={create}>
          <div><div className="setup-eyebrow">NEW STAFF INVITATION</div><h2>Invite a team member</h2><p>The invitee must sign in using the same email address. Invitations expire after seven days.</p></div>
          <label>Staff email<input type="email" required value={inviteEmail} onChange={e => setInviteEmail(e.target.value)} placeholder="name@institution.edu" /></label>
          <label>Institution role<select value={role} onChange={e => setRole(e.target.value)}><option value="faculty">Faculty</option><option value="hod">Head of Department (HOD)</option><option value="principal">Principal</option></select></label>
          <button className="setup-primary" disabled={busy || !inviteEmail.trim()}>{busy ? "Creating invitation…" : "Create secure invitation ↗"}</button>
        </form>
        {createdToken && <div className="staff-token-panel"><strong>One-time invitation token</strong><p>Copy and send this token through a secure channel. It will not be shown again after leaving this screen.</p><code>{createdToken}</code><button type="button" className="setup-secondary" onClick={() => navigator.clipboard.writeText(createdToken).then(() => setNotice("Invitation token copied."))}>Copy token</button></div>}
        <div className="staff-invitation-list"><div className="staff-list-heading"><div><div className="setup-eyebrow">ACCESS CONTROL</div><h2>Invitation activity</h2></div><button type="button" className="setup-secondary" disabled={busy} onClick={() => refresh().catch(err => setError(err.message))}>Refresh</button></div>
          {invitations.length ? invitations.map(item => <article className="staff-invitation-row" key={item.id}><div><strong>{item.email}</strong><span>{item.role.toUpperCase()} · Expires {new Date(item.expires_at).toLocaleDateString()}</span></div><div className="staff-invitation-actions"><small>{item.accepted_at ? "Accepted" : item.revoked_at ? "Revoked" : new Date(item.expires_at) < new Date() ? "Expired" : "Pending"}</small>{!item.accepted_at && !item.revoked_at && <button type="button" className="setup-secondary" disabled={busy} onClick={() => revoke(item.id)}>Revoke</button>}</div></article>) : <p className="staff-empty">No staff invitations yet.</p>}
        </div>
      </>}
    </section>
    <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
  </main>;
}
