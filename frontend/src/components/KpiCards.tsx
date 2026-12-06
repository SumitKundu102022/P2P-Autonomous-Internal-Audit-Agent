import { AuditFinding } from "../App";

export default function KpiCards({ findings }: { findings: AuditFinding[] }) {
  const totalExposure = findings.reduce((sum, f) => sum + Number(f.invoice_amount || 0), 0);
  const highRiskCount = findings.filter((f) => f.risk_severity === "HIGH").length;
  const piiProtected = findings.filter((f) => f.pii_redacted).length;

  const cards = [
    {
      label: "Total Financial Exposure",
      value: `₹${totalExposure.toLocaleString("en-IN")}`,
      accent: "text-cyan-300",
      glow: "hover:border-cyan-500/40",
    },
    {
      label: "Total Control Gaps",
      value: findings.length.toString(),
      accent: "text-indigo-300",
      glow: "hover:border-indigo-500/40",
    },
    {
      label: "High-Severity Flags",
      value: highRiskCount.toString(),
      accent: "text-rose-400",
      glow: "hover:border-rose-500/40",
    },
    {
      label: "PII-Redacted AI Runs",
      value: `${piiProtected} / ${findings.length}`,
      accent: "text-emerald-400",
      glow: "hover:border-emerald-500/40",
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {cards.map((c) => (
        <div
          key={c.label}
          className={`bg-slate-900/75 backdrop-blur-md border border-slate-800/90 rounded-xl p-4 shadow-lg shadow-black/30 transition-colors ${c.glow}`}
        >
          <p className="text-xs text-slate-400 font-medium uppercase tracking-wider">{c.label}</p>
          <p className={`text-2xl font-bold mt-1.5 font-mono tabular-nums ${c.accent}`}>{c.value}</p>
        </div>
      ))}
    </div>
  );
}
