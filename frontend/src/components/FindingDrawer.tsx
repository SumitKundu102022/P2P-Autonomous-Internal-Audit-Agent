import { X, Download } from "lucide-react";
import { AuditFinding } from "../App";

interface Props {
  finding: AuditFinding;
  apiBase: string;
  onClose: () => void;
}

export default function FindingDrawer({ finding, apiBase, onClose }: Props) {
  const shapEntries = finding.shap_top_reasons ? Object.entries(finding.shap_top_reasons) : [];

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex justify-end z-50">
      <div className="bg-[#0B1020]/95 backdrop-blur-xl border-l border-slate-800 text-slate-100 w-full max-w-lg h-full p-6 overflow-y-auto shadow-2xl space-y-5">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <div>
            <h3 className="font-bold text-base text-slate-50">
              <span className="font-mono text-cyan-300">{finding.invoice_number}</span> — {finding.vendor_name}
            </h3>
            <p className="text-xs text-slate-400">
              {finding.control_gap_type} ({finding.risk_severity})
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 text-slate-400 hover:text-slate-100 hover:bg-slate-800 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
            RAG Policy Citation
          </h4>
          <p className="text-sm bg-amber-500/10 border border-amber-500/30 text-amber-100 p-3 rounded-lg">
            {finding.policy_citation}
          </p>
        </div>

        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
            Executive Audit Memo
          </h4>
          <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-line bg-slate-900/70 border border-slate-800/80 p-3.5 rounded-lg">
            {finding.executive_memo}
          </p>
        </div>

        {shapEntries.length > 0 && (
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
              SHAP Anomaly Drivers (Score: {finding.ml_anomaly_score})
            </h4>
            <div className="space-y-2">
              {shapEntries.map(([feature, val]) => (
                <div
                  key={feature}
                  className="flex items-center justify-between text-xs bg-slate-900/80 p-2.5 rounded-lg border border-slate-800"
                >
                  <span className="font-mono text-slate-300">{feature}</span>
                  <span className="font-mono font-semibold text-rose-400">{val}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        <a
          href={`${apiBase}/audit/report/${finding.finding_id}/pdf`}
          target="_blank"
          rel="noreferrer"
          className="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-cyan-500 to-indigo-500 text-slate-950 py-2.5 rounded-lg text-sm font-semibold hover:from-cyan-400 hover:to-indigo-400 transition-all shadow-[0_0_24px_-4px_rgba(34,211,238,0.4)]"
        >
          <Download className="w-4 h-4" /> Export Executive Audit Memo (PDF)
        </a>
      </div>
    </div>
  );
}
