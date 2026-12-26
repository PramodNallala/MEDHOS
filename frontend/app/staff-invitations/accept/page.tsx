"use client";

import { useState } from "react";
import type { FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_MEDHOS_API_URL || "http://localhost:8000";

export default function AcceptStaffInvitationPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API}/api/v1/auth/login`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Sign-in failed.");
      setAccessToken(data.access_token);
      setNotice("Identity verified. Enter the invitation token you received from your institution.");
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to sign in."); }
    finally { setBusy(false); }
  }

  async function accept(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API}/api/v1/staff-invitations/accept`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${accessToken}` },
        body: JSON.stringify({ token: token.trim() }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Invitation could not be accepted.");
      setNotice(`Invitation accepted. Your active ${data.role.toUpperCase()} membership is now connected to institution ${data.institution_id}. Sign in to your staff portal to continue.`);
      setToken("");
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to accept invitation."); }
    finally { setBusy(false); }
  }

  return <main className="setup-shell">
    <header className="setup-header"><a className="setup-brand" href="/"><span className="setup-mark">M</span><span><strong>MEDHOS</strong><small>STAFF ACCESS ACTIVATION</small></span></a><div className="setup-slogan">People | Process | AI | Campuses — A Brighter Tomorrow</div></header>
    <section className="setup-hero"><div className="setup-eyebrow">404 ENGINEERS · SECURE INVITATION</div><h1>Your campus role<br /><span>starts here.</span></h1><p>Connect your global MEDHOS identity to the institution that invited you. Your invitation is single-use and expires after seven days.</p></section>
    <section className="setup-card">
      {error && <div className="setup-alert error" role="alert">{error}</div>}
      {notice && <div className="setup-alert" role="status">{notice}</div>}
      {!accessToken ? <form className="setup-form" onSubmit={signIn}>
        <div><div className="setup-eyebrow">STEP 1 · VERIFY IDENTITY</div><h2>Sign in to MEDHOS</h2><p>Use the exact email address that received the institution invitation.</p></div>
        <label>Invited email<input type="email" required value={email} onChange={e => setEmail(e.target.value)} autoComplete="username" /></label>
        <label>Password<input type="password" required value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" /></label>
        <button className="setup-primary" disabled={busy}>{busy ? "Verifying…" : "Verify my identity ↗"}</button>
      </form> : <form className="setup-form" onSubmit={accept}>
        <div><div className="setup-eyebrow">STEP 2 · ACCEPT INVITATION</div><h2>Activate institution access</h2><p>Paste the one-time invitation token supplied by your institution administrator.</p></div>
        <label>Invitation token<textarea required rows={4} value={token} onChange={e => setToken(e.target.value)} placeholder="Paste your secure invitation token" /></label>
        <button className="setup-primary" disabled={busy || !token.trim()}>{busy ? "Activating membership…" : "Accept invitation ↗"}</button>
        <button type="button" className="setup-secondary" onClick={() => { setAccessToken(""); setPassword(""); setToken(""); setNotice(""); }}>Sign out</button>
      </form>}
    </section>
    <footer className="setup-footer"><span>MEDHOS · VERSION 0.1.00 · 404 ENGINEERS</span><span>FAST · RELIABLE · EFFICIENT · SECURE · UNIQUE</span></footer>
  </main>;
}
