import { useEffect, useMemo, useRef } from "react";
import { useRun } from "../useRun";
import { deriveRun, STATUS } from "../derive";
import Timeline from "./Timeline";
import Report from "./Report";

export default function RunPanel({ runId, onFinish }) {
  const { events, report, connError } = useRun(runId);
  const logRef = useRef(null);

  // Live events while running; a saved report's events when reopening an old run
  const all = events.length ? events : report?.events || [];
  const run = useMemo(() => deriveRun(all), [all]);
  const status = report?.status || run.finalStatus || "running";
  const chip = STATUS[status] || STATUS.running;
  const t0 = all[0]?.ts;

  useEffect(() => {
    if (report) onFinish?.(runId);
  }, [report]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [all.length]);

  return (
    <section className="rounded-2xl border border-line bg-white">
      <div className="flex items-center justify-between gap-3 border-b border-line px-5 py-4">
        <div>
          <h2 className="font-display text-lg font-bold">Run progress</h2>
          <p className="text-sm text-ink/55">Run {runId}</p>
        </div>
        <span className={"rounded-full px-3 py-1 text-sm font-semibold " + chip.cls}>{chip.label}</span>
      </div>

      <div className="px-5 py-5">
        <Timeline run={run} />

        {connError && !report && <p className="mt-4 text-sm text-warn">{connError}</p>}
        {report && <Report report={report} />}

        <details open className="mt-6 rounded-xl border border-line">
          <summary className="cursor-pointer px-4 py-3 text-sm font-medium">
            Activity log ({all.length})
          </summary>
          <ul ref={logRef} className="max-h-72 space-y-1 overflow-auto border-t border-line px-4 py-3 text-sm">
            {all.map((e, i) => (
              <li key={i} className="flex gap-3">
                <span className="w-14 shrink-0 tabular-nums text-ink/45">
                  {t0 ? `+${(e.ts - t0).toFixed(1)}s` : ""}
                </span>
                <span className={e.type.includes("error") ? "text-bad" : ""}>{e.message}</span>
              </li>
            ))}
          </ul>
        </details>
      </div>
    </section>
  );
}