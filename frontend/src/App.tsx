import { useEffect, useRef, useState } from "react";
import axios from "axios";
import { ShieldAlert, Play, FileSearch, Lock, Loader2 } from "lucide-react";
import KpiCards from "./components/KpiCards";
import RiskMatrixTable from "./components/RiskMatrixTable";
import FindingDrawer from "./components/FindingDrawer";
import AuditLogView from "./components/AuditLogView";
import AuditStatusIndicator, { AuditRunStatus } from "./components/AuditStatusIndicator";

export interface AuditFinding {
  finding_id: number;
  invoice_id: number;
  invoice_number: string;
  vendor_name: string;
  invoice_amount: number;
  detection_source: "SQL_RULE" | "ML_ANOMALY" | "BOTH";
  control_gap_type: string;
  ml_anomaly_score: number | null;
  shap_top_reasons: Record<string, number> | null;
  risk_severity: "HIGH" | "MEDIUM" | "LOW";
  policy_citation: string;
  executive_memo: string;
  pii_redacted?: boolean;
  model_name?: string;
  retrieved_chunk_ids?: string[];
  schema_validation_passed?: boolean;
  latency_ms?: number;
  logged_at?: string;
  created_at?: string;
}

const API_BASE =
  (import.meta as ImportMeta & { env: { VITE_API_BASE_URL?: string } }).env
    .VITE_API_BASE_URL || "http://127.0.0.1:8000";

export default function App() {
  const [findings, setFindings] = useState<AuditFinding[]>([]);
  const [selected, setSelected] = useState<AuditFinding | null>(null);
  const [activeTab, setActiveTab] = useState<"rcm" | "governance">("rcm");
  const [loading, setLoading] = useState(false);
  const [auditStatus, setAuditStatus] = useState<AuditRunStatus>("idle");
  const [auditProgress, setAuditProgress] = useState(0);
  const [findingsProcessed, setFindingsProcessed] = useState<number | null>(null);
  const [skippedExisting, setSkippedExisting] = useState<number | null>(null);
  const [auditError, setAuditError] = useState<string | null>(null);

  const progressTimerRef = useRef<number | null>(null);
  const dismissTimerRef = useRef<number | null>(null);

  const clearTimers = () => {
    if (progressTimerRef.current !== null) {
      window.clearInterval(progressTimerRef.current);
      progressTimerRef.current = null;
    }
    if (dismissTimerRef.current !== null) {
      window.clearTimeout(dismissTimerRef.current);
      dismissTimerRef.current = null;
    }
  };

  const fetchFindings = async () => {
    const res = await axios.get(`${API_BASE}/audit/findings`);
    setFindings(res.data.findings || []);
  };

  const runAudit = async () => {
    clearTimers();
    setLoading(true);
    setAuditStatus("running");
    setAuditProgress(4);
    setFindingsProcessed(null);
    setSkippedExisting(null);
    setAuditError(null);

    progressTimerRef.current = window.setInterval(() => {
      setAuditProgress((prev) => {
        if (prev < 20) return Math.min(20, prev + 2.5);
        if (prev < 45) return Math.min(45, prev + 1.8);
        if (prev < 70) return Math.min(70, prev + 1.4);
        if (prev < 95) return Math.min(95, prev + Math.max(0.2, (95 - prev) * 0.04));
        return prev;
      });
    }, 200);

    try {
      const res = await axios.post(`${API_BASE}/audit/run`);
      await fetchFindings();
      clearTimers();
      setAuditProgress(100);
      setAuditStatus("completed");
      setFindingsProcessed(
        typeof res.data?.findings_processed === "number"
          ? res.data.findings_processed
          : null
      );
      setSkippedExisting(
        typeof res.data?.skipped_existing === "number"
          ? res.data.skipped_existing
          : null
      );
      dismissTimerRef.current = window.setTimeout(() => {
        setAuditStatus("idle");
      }, 10000);
    } catch (err) {
      clearTimers();
      const message = axios.isAxiosError(err)
        ? err.response?.data?.detail || err.message
        : "Failed to run audit.";
      setAuditError(message);
      setAuditStatus("error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFindings().catch((err) => {
      console.error("Failed to fetch initial findings:", err);
    });
    return () => clearTimers();
  }, []);

  return (
    <div className="min-h-screen neural-bg text-slate-100">
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#0B1020]/80 backdrop-blur-xl px-6 py-4 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="p-2 rounded-xl bg-gradient-to-br from-cyan-500/20 to-indigo-500/20 border border-cyan-400/30 shadow-[0_0_20px_-4px_rgba(34,211,238,0.35)]">
            <ShieldAlert className="w-6 h-6 text-cyan-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-slate-50">
                P2P Autonomous Internal Audit Agent
              </h1>
              <span className="hidden sm:inline-flex items-center gap-1 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 text-[10px] font-mono uppercase tracking-wider text-cyan-300">
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
                Neural Ops
              </span>
            </div>
            <p className="text-xs text-slate-400 font-mono">
              SQL Controls + Isolation Forest/SHAP + LangGraph RAG
            </p>
          </div>
        </div>
        <button
          onClick={runAudit}
          disabled={loading}
          className="flex items-center gap-2 bg-gradient-to-r from-cyan-500 to-indigo-500 text-slate-950 px-4 py-2 rounded-lg text-sm font-semibold hover:from-cyan-400 hover:to-indigo-400 disabled:opacity-75 transition-all shadow-[0_0_24px_-4px_rgba(34,211,238,0.45)]"
        >
          {loading ? (
            <Loader2 className="w-4 h-4 animate-spin text-slate-950" />
          ) : (
            <Play className="w-4 h-4 fill-slate-950" />
          )}
          {loading ? `Auditing... ${Math.round(auditProgress)}%` : "Run Full Audit"}
        </button>
      </header>

      <main className="max-w-7xl mx-auto p-6 space-y-6">
        <AuditStatusIndicator
          status={auditStatus}
          progress={auditProgress}
          findingsProcessed={findingsProcessed}
          skippedExisting={skippedExisting}
          errorMessage={auditError}
          onDismiss={() => {
            clearTimers();
            setAuditStatus("idle");
          }}
        />
        <KpiCards findings={findings} />

        <div className="flex gap-2 border-b border-slate-800/90">
          <button
            onClick={() => setActiveTab("rcm")}
            className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
              activeTab === "rcm"
                ? "border-cyan-400 text-cyan-300"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            <FileSearch className="w-4 h-4" /> Risk & Control Matrix (RCM)
          </button>
          <button
            onClick={() => setActiveTab("governance")}
            className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
              activeTab === "governance"
                ? "border-cyan-400 text-cyan-300"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            <Lock className="w-4 h-4" /> AI Governance & Audit Logs
          </button>
        </div>

        {activeTab === "rcm" ? (
          <RiskMatrixTable findings={findings} onSelect={setSelected} />
        ) : (
          <AuditLogView findings={findings} />
        )}
      </main>

      {selected && (
        <FindingDrawer
          finding={selected}
          apiBase={API_BASE}
          onClose={() => setSelected(null)}
        />
      )}
    </div>
  );
}
