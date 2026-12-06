import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Database,
  Loader2,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";

export type AuditRunStatus = "idle" | "running" | "completed" | "error";

interface AuditStatusIndicatorProps {
  status: AuditRunStatus;
  progress: number;
  findingsProcessed: number | null;
  skippedExisting?: number | null;
  errorMessage: string | null;
  onDismiss: () => void;
}

interface PipelineStage {
  id: string;
  label: string;
  description: string;
  minProgress: number;
  icon: typeof Database;
}

const PIPELINE_STAGES: PipelineStage[] = [
  {
    id: "sql",
    label: "SQL Controls",
    description: "Checking SoD violations and No-PO invoice thresholds...",
    minProgress: 0,
    icon: Database,
  },
  {
    id: "ml",
    label: "ML & SHAP",
    description: "Scoring anomalies with Isolation Forest & computing SHAP drivers...",
    minProgress: 20,
    icon: Activity,
  },
  {
    id: "rag",
    label: "PII & RAG Policy",
    description: "Redacting sensitive fields and retrieving ChromaDB policy clauses...",
    minProgress: 45,
    icon: ShieldCheck,
  },
  {
    id: "llm",
    label: "AI Assessment",
    description: "Generating structured risk memos and remediation steps...",
    minProgress: 70,
    icon: Sparkles,
  },
];

function getActiveStageIndex(progress: number): number {
  for (let i = PIPELINE_STAGES.length - 1; i >= 0; i--) {
    if (progress >= PIPELINE_STAGES[i].minProgress) {
      return i;
    }
  }
  return 0;
}

export default function AuditStatusIndicator({
  status,
  progress,
  findingsProcessed,
  skippedExisting = null,
  errorMessage,
  onDismiss,
}: AuditStatusIndicatorProps) {
  if (status === "idle") {
    return null;
  }

  const clampedProgress = Math.min(100, Math.max(0, Math.round(progress)));
  const activeStageIdx = getActiveStageIndex(clampedProgress);
  const activeStage = PIPELINE_STAGES[activeStageIdx];

  const radius = 22;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clampedProgress / 100) * circumference;

  const isRunning = status === "running";
  const isCompleted = status === "completed";
  const isError = status === "error";

  const ActiveIcon = isCompleted
    ? CheckCircle2
    : isError
      ? AlertTriangle
      : activeStage.icon;

  const ringStrokeClass = isCompleted
    ? "text-emerald-400"
    : isError
      ? "text-rose-400"
      : "text-cyan-400";

  const barFillClass = isCompleted
    ? "bg-emerald-400"
    : isError
      ? "bg-rose-500"
      : "bg-gradient-to-r from-cyan-400 via-indigo-400 to-violet-400";

  const cardAccentClass = isCompleted
    ? "border-emerald-500/35 bg-emerald-950/25 shadow-[0_0_30px_-10px_rgba(16,185,129,0.25)]"
    : isError
      ? "border-rose-500/35 bg-rose-950/25 shadow-[0_0_30px_-10px_rgba(244,63,94,0.25)]"
      : "border-cyan-500/35 bg-slate-900/80 shadow-[0_0_30px_-10px_rgba(34,211,238,0.25)]";

  const title = isCompleted
    ? "Full Audit Completed"
    : isError
      ? "Audit Run Failed"
      : activeStage.label;

  const subtitle = isCompleted
    ? findingsProcessed === 0 && skippedExisting && skippedExisting > 0
      ? `No new findings — all ${skippedExisting} flagged invoice${skippedExisting === 1 ? "" : "s"} are already audited.`
      : findingsProcessed !== null
        ? `Processed ${findingsProcessed} new finding${findingsProcessed === 1 ? "" : "s"}${
            skippedExisting ? ` (${skippedExisting} already audited skipped)` : ""
          } and updated Risk Matrix & Governance logs.`
        : "Risk & Control Matrix and Governance logs have been refreshed."
    : isError
      ? errorMessage || "An unexpected error occurred while running the audit."
      : activeStage.description;

  return (
    <section
      aria-live="polite"
      className={`border rounded-xl p-4 backdrop-blur-md transition-colors duration-300 ${cardAccentClass}`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-4 min-w-0">
          {/* Animated circular percentage ring + center icon */}
          <div className="relative flex-shrink-0 w-14 h-14 flex items-center justify-center">
            {isRunning && (
              <span className="absolute inset-1 rounded-full bg-cyan-400/20 animate-ping" />
            )}
            <svg className="w-14 h-14 -rotate-90" viewBox="0 0 56 56">
              <circle
                cx="28"
                cy="28"
                r={radius}
                fill="none"
                stroke="currentColor"
                strokeWidth="4"
                className="text-slate-800"
              />
              <circle
                cx="28"
                cy="28"
                r={radius}
                fill="none"
                stroke="currentColor"
                strokeWidth="4"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                className={`${ringStrokeClass} transition-all duration-300 ease-out`}
              />
            </svg>
            <div className="absolute inset-0 flex items-center justify-center">
              <ActiveIcon
                className={`w-5 h-5 ${
                  isCompleted
                    ? "text-emerald-400"
                    : isError
                      ? "text-rose-400"
                      : "text-cyan-300 animate-pulse"
                }`}
              />
            </div>
          </div>

          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-sm font-semibold text-slate-50">{title}</h2>
              {isRunning && (
                <span className="inline-flex items-center gap-1 rounded-full border border-cyan-500/30 bg-cyan-500/15 px-2 py-0.5 text-[11px] font-medium text-cyan-300">
                  <Loader2 className="w-3 h-3 animate-spin" />
                  In Progress
                </span>
              )}
              {isCompleted && (
                <span className="inline-flex items-center rounded-full border border-emerald-500/30 bg-emerald-500/15 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
                  100% Complete
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-0.5 truncate sm:whitespace-normal">
              {subtitle}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 flex-shrink-0">
          <div className="text-right">
            <span
              className={`text-xl font-bold font-mono tabular-nums ${
                isCompleted
                  ? "text-emerald-400"
                  : isError
                    ? "text-rose-400"
                    : "text-cyan-300"
              }`}
            >
              {clampedProgress}%
            </span>
          </div>
          {!isRunning && (
            <button
              type="button"
              onClick={onDismiss}
              aria-label="Dismiss audit status"
              className="p-1 rounded-md text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Linear progress bar */}
      <div className="mt-3 w-full h-2 bg-slate-800/90 rounded-full overflow-hidden">
        <div
          className={`relative h-full rounded-full transition-all duration-300 ease-out ${barFillClass}`}
          style={{ width: `${clampedProgress}%` }}
        >
          {isRunning && (
            <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/40 to-transparent animate-shimmer" />
          )}
        </div>
      </div>

      {/* Pipeline step indicators */}
      <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-2">
        {PIPELINE_STAGES.map((stage, idx) => {
          const StageIcon = stage.icon;
          const stepDone = isCompleted || (!isError && idx < activeStageIdx);
          const stepActive = isRunning && idx === activeStageIdx;

          return (
            <div
              key={stage.id}
              className={`flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs transition-colors ${
                stepDone
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                  : stepActive
                    ? "border-cyan-400/40 bg-cyan-500/15 text-cyan-200 font-medium"
                    : "border-slate-800 bg-slate-950/60 text-slate-500"
              }`}
            >
              {stepDone ? (
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0" />
              ) : stepActive ? (
                <Loader2 className="w-3.5 h-3.5 text-cyan-300 animate-spin flex-shrink-0" />
              ) : (
                <StageIcon className="w-3.5 h-3.5 flex-shrink-0" />
              )}
              <span className="truncate">{stage.label}</span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
