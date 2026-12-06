import { TOOLS } from "../derive";

const LABEL = {
  pending: "Waiting",
  running: "Working",
  retrying: "Retrying",
  error: "Failed, will retry",
  done: "Done",
  failed: "Failed",
  skipped: "Skipped (optional step)",
  notrun: "Not run",
};

function Node({ status, color }) {
  const base = "grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-semibold";
  if (status === "done")
    return <span className={base + " text-white"} style={{ background: color }}>✓</span>;
  if (status === "running" || status === "retrying")
    return (
      <span className={base + " border-2 bg-white"} style={{ borderColor: color }}>
        <span className="h-2.5 w-2.5 animate-pulse rounded-full" style={{ background: color }} />
      </span>
    );
  if (status === "error" || status === "failed")
    return <span className={base + " bg-bad text-white"}>!</span>;
  if (status === "skipped")
    return <span className={base + " border border-line bg-paper text-ink/50"}>–</span>;
  return <span className={base + " border border-dashed border-ink/25 bg-white"} />;
}

export default function Timeline({ run }) {
  if (run.steps.length === 0) {
    const failed = run.notes.length > 0;
    return (
      <div className="flex items-start gap-3">
        <Node status={failed ? "failed" : "running"} color="#3347E0" />
        <div>
          <p className="text-sm font-semibold">{failed ? "Couldn't plan this workflow" : "Planning"}</p>
          <p className="text-sm text-ink/65">
            {failed ? run.notes[run.notes.length - 1] : "Reading your request and deciding which steps to run."}
          </p>
        </div>
      </div>
    );
  }

  return (
    <ol>
      {run.steps.map((s, i) => {
        const tool = TOOLS[s.action] || { name: s.action, color: "#64748B" };
        const last = i === run.steps.length - 1;
        return (
          <li key={s.id} className="relative flex gap-4 pb-6 last:pb-0">
            {!last && (
              <span
                aria-hidden="true"
                className="absolute bottom-0 left-[13px] top-7 w-0.5 transition-colors duration-500"
                style={{ background: s.status === "done" ? tool.color : "#D9DEEA" }}
              />
            )}
            <Node status={s.status} color={tool.color} />
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-baseline gap-x-2">
                <span className="text-sm font-semibold" style={{ color: tool.color }}>{tool.name}</span>
                <span className="text-xs text-ink/55">
                  {LABEL[s.status]}
                  {s.status === "done" && s.attempt > 1 ? ` after ${s.attempt} attempts` : ""}
                  {(s.status === "running" || s.status === "retrying") && s.attempt > 1
                    ? ` (attempt ${s.attempt} of 3)` : ""}
                </span>
              </div>
              <p className="text-sm">{s.description}</p>
              {s.error && (
                <p className="mt-1.5 break-words rounded-lg bg-bad/10 px-3 py-2 text-sm text-bad">{s.error}</p>
              )}
              {s.output?.url && (
                <a
                  href={s.output.url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1 inline-block text-sm font-medium text-brand hover:underline"
                >
                  Open the result
                </a>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}