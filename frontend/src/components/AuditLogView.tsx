import { AuditFinding } from "../App";

function formatDateTime(timestamp?: string): { date: string; time: string } {
  if (!timestamp) {
    return { date: "-", time: "-" };
  }
  const parsed = new Date(timestamp);
  if (Number.isNaN(parsed.getTime())) {
    return { date: "-", time: "-" };
  }
  return {
    date: parsed.toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    }),
    time: parsed.toLocaleTimeString("en-IN", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: true,
    }),
  };
}

export default function AuditLogView({ findings }: { findings: AuditFinding[] }) {
  const sortedFindings = [...findings].sort((a, b) => b.finding_id - a.finding_id);

  return (
    <div className="bg-slate-900/75 backdrop-blur-md border border-slate-800/90 rounded-xl shadow-lg shadow-black/30 overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-950/60 text-slate-400 border-b border-slate-800/90 text-xs uppercase tracking-wider">
          <tr>
            <th className="p-3">Finding #</th>
            <th className="p-3">Date</th>
            <th className="p-3">Time</th>
            <th className="p-3">Model</th>
            <th className="p-3">PII Redacted</th>
            <th className="p-3">Schema Valid</th>
            <th className="p-3">Grounded Chunks</th>
            <th className="p-3">Latency</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/70">
          {sortedFindings.length === 0 ? (
            <tr>
              <td colSpan={8} className="p-6 text-center text-sm text-slate-400">
                No audit logs recorded yet. Click Run Full Audit to generate governance logs.
              </td>
            </tr>
          ) : (
            sortedFindings.map((f) => {
              const { date, time } = formatDateTime(f.logged_at || f.created_at);
              return (
                <tr key={f.finding_id} className="hover:bg-cyan-500/5 transition-colors">
                  <td className="p-3 font-mono font-medium text-cyan-300">#{f.finding_id}</td>
                  <td className="p-3 text-xs text-slate-300 whitespace-nowrap">{date}</td>
                  <td className="p-3 text-xs font-mono text-slate-400 whitespace-nowrap">{time}</td>
                  <td className="p-3 font-mono text-xs text-indigo-300">{f.model_name || "N/A"}</td>
                  <td className="p-3 font-medium">
                    <span className={f.pii_redacted ? "text-emerald-400" : "text-rose-400"}>
                      {f.pii_redacted ? "Yes" : "No"}
                    </span>
                  </td>
                  <td className="p-3 font-medium">
                    <span className={f.schema_validation_passed ? "text-emerald-400" : "text-rose-400"}>
                      {f.schema_validation_passed ? "Passed" : "Failed"}
                    </span>
                  </td>
                  <td className="p-3 text-xs font-mono text-slate-400">
                    {(f.retrieved_chunk_ids || []).join(", ")}
                  </td>
                  <td className="p-3 text-xs font-mono text-slate-300 whitespace-nowrap">
                    {f.latency_ms ? `${f.latency_ms} ms` : "-"}
                  </td>
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </div>
  );
}
