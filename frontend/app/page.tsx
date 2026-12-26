const modules = [
  "Academic intelligence",
  "Attendance and progress",
  "Fees and records",
  "Skills and careers",
  "JARVIS AI assistant",
];

export default function HomePage() {
  return (
    <main style={{ maxWidth: 960, margin: "0 auto", padding: "72px 24px" }}>
      <p style={{ color: "#9ca3af", letterSpacing: 3, fontSize: 12 }}>
        404 ENGINEERS PRESENTS
      </p>
      <h1 style={{ fontSize: "clamp(42px, 8vw, 76px)", marginBottom: 12 }}>
        MEDHOS
      </h1>
      <p style={{ color: "#9ca3af", fontSize: 20, maxWidth: 680, lineHeight: 1.6 }}>
        An AI-Native University Operating System designed to make campus
        operations intelligent, connected, and reliable.
      </p>
      <section style={{ marginTop: 56 }}>
        <h2>One intelligent campus platform</h2>
        <ul style={{ color: "#cbd5e1", lineHeight: 2.2 }}>
          {modules.map((module) => <li key={module}>{module}</li>)}
        </ul>
      </section>
      <p style={{ marginTop: 64, color: "#64748b", fontSize: 13 }}>
        Version 0.1.00 · Early development
      </p>
    </main>
  );
}
