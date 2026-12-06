import { useState } from "react";
import { Search, X } from "lucide-react";
import { AuditFinding } from "../App";

interface Props {
  findings: AuditFinding[];
  onSelect: (finding: AuditFinding) => void;
}

export default function RiskMatrixTable({ findings, onSelect }: Props) {
  const [severityFilter, setSeverityFilter] = useState<string>("ALL");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const normalizedQuery = searchQuery.trim().toLowerCase();
  const filtered = findings.filter((f) => {
    const matchesSeverity = severityFilter === "ALL" || f.risk_severity === severityFilter;
    if (!matchesSeverity) return false;
    if (!normalizedQuery) return true;

    const searchableText = [
      f.invoice_number,
      f.vendor_name,
      f.control_gap_type,
      f.detection_source,
      f.risk_severity,
      String(f.invoice_amount),
    ]
      .join(" ")
      .toLowerCase();

    return searchableText.includes(normalizedQuery);
  });

  const badgeColor = (sev: string) =>
    sev === "HIGH"
      ? "bg-rose-500/15 text-rose-300 border border-rose-500/30"
      : sev === "MEDIUM"
      ? "bg-amber-500/15 text-amber-300 border border-amber-500/30"
      : "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30";

  return (
    <div className="bg-slate-900/75 backdrop-blur-md border border-slate-800/90 rounded-xl shadow-lg shadow-black/30 overflow-hidden">
      <div className="p-4 border-b border-slate-800/90 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <h2 className="font-semibold text-sm text-slate-100">Flagged Transactions</h2>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-500 absolute left-2.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search invoice, vendor, gap..."
              aria-label="Search flagged transactions"
              className="bg-slate-950/80 border border-slate-700/80 text-slate-100 placeholder:text-slate-500 rounded-lg pl-8 pr-7 py-1.5 text-sm w-56 sm:w-64 focus:outline-none focus:ring-2 focus:ring-cyan-400/20 focus:border-cyan-400"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                aria-label="Clear search"
                className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-200"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="bg-slate-950/80 border border-slate-700/80 text-slate-100 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-400/20 focus:border-cyan-400"
          >
            <option value="ALL">All Severities</option>
            <option value="HIGH">High Risk</option>
            <option value="MEDIUM">Medium Risk</option>
            <option value="LOW">Low Risk</option>
          </select>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-950/60 text-slate-400 border-b border-slate-800/90 text-xs uppercase tracking-wider">
            <tr>
              <th className="p-3">Invoice</th>
              <th className="p-3">Vendor</th>
              <th className="p-3">Amount</th>
              <th className="p-3">Control Gap</th>
              <th className="p-3">Source</th>
              <th className="p-3">Severity</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={6} className="p-6 text-center text-sm text-slate-400">
                  {findings.length === 0
                    ? "No flagged transactions yet. Click Run Full Audit to scan invoices."
                    : "No matching flagged transactions found."}
                </td>
              </tr>
            ) : (
              filtered.map((f) => (
                <tr
                  key={f.finding_id}
                  onClick={() => onSelect(f)}
                  className="hover:bg-cyan-500/5 cursor-pointer transition-colors"
                >
                  <td className="p-3 font-mono font-medium text-cyan-300">{f.invoice_number}</td>
                  <td className="p-3 text-slate-200">{f.vendor_name}</td>
                  <td className="p-3 font-mono text-slate-200">
                    ₹{Number(f.invoice_amount).toLocaleString("en-IN")}
                  </td>
                  <td className="p-3 text-slate-300">{f.control_gap_type}</td>
                  <td className="p-3 text-xs font-mono text-slate-400">{f.detection_source}</td>
                  <td className="p-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${badgeColor(f.risk_severity)}`}>
                      {f.risk_severity}
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
