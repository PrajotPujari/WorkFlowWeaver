import { useState } from "react";
import { TOOLS } from "../derive";

const PARAM_LABEL = { title: "Title", name: "File name", content: "Content", text: "Message" };
const LONG = new Set(["content", "text"]);

const field =
  "w-full rounded-lg border border-line bg-white px-3 py-2 text-sm focus:border-brand focus:outline-none " +
  "focus-visible:ring-2 focus-visible:ring-brand/30";

export default function PlanPreview({ preview, running, onChange, onRun, onDiscard }) {
  const [open, setOpen] = useState(null);
  const [error, setError] = useState("");
  const steps = preview.steps;
  const hasPlaceholders = steps.some((s) => JSON.stringify(s.params).includes("{{"));

  function setParam(stepId, key, value) {
    onChange(
      steps.map((s) => (s.id === stepId ? { ...s, params: { ...s.params, [key]: value } } : s))
    );
  }

  async function approve() {
    setError("");
    try {
      await onRun();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="rounded-2xl border border-line bg-white">
      <div className="border-b border-line px-5 py-4">
        <h2 className="font-display text-lg font-bold">Review the plan</h2>
        <p className="text-sm text-ink/65">
          Nothing has run yet. WorkflowWeaver will do these {steps.length} steps in order. Edit anything,
          then approve.
        </p>
      </div>

      <div className="px-5 py-5">
        <div className="mb-5 flex flex-wrap items-center gap-y-2" aria-hidden="true">
          {steps.map((s, i) => {
            const tool = TOOLS[s.action] || { name: s.action, color: "#64748B" };
            const next = steps[i + 1] && (TOOLS[steps[i + 1].action]?.color || "#64748B");
            return (
              <div key={s.id} className="flex items-center">
                <span className="rounded-full px-3 py-1 text-xs font-semibold text-white" style={{ background: tool.color }}>
                  {tool.name}
                </span>
                {next && (
                  <span className="mx-1 h-0.5 w-6" style={{ background: `linear-gradient(90deg, ${tool.color}, ${next})` }} />
                )}
              </div>
            );
          })}
        </div>

        <ol>
          {steps.map((s, i) => {
            const tool = TOOLS[s.action] || { name: s.action, color: "#64748B" };
            const last = i === steps.length - 1;
            const keys = Object.keys(s.params).filter((k) => PARAM_LABEL[k]);
            return (
              <li key={s.id} className="relative flex gap-4 pb-6 last:pb-0">
                {!last && (
                  <span aria-hidden="true" className="absolute bottom-0 left-[13px] top-7 w-0.5" style={{ background: tool.color, opacity: 0.35 }} />
                )}
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-semibold text-white" style={{ background: tool.color }}>
                  {i + 1}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-baseline gap-x-2">
                    <span className="text-sm font-semibold" style={{ color: tool.color }}>{tool.name}</span>
                    <span className="text-xs text-ink/55">
                      {s.critical ? "If this fails, earlier steps are undone" : "Optional: if this fails, the run continues"}
                    </span>
                  </div>
                  <p className="text-sm">{s.description}</p>

                  <button
                    type="button"
                    onClick={() => setOpen(open === s.id ? null : s.id)}
                    aria-expanded={open === s.id}
                    className="mt-1 text-sm font-medium text-brand hover:underline"
                  >
                    {open === s.id ? "Hide details" : "View and edit details"}
                  </button>

                  {open === s.id && (
                    <div className="mt-2 space-y-3 rounded-xl bg-paper/70 p-3">
                      {keys.map((k) => (
                        <div key={k}>
                          <label htmlFor={`${s.id}-${k}`} className="mb-1 block text-xs font-medium text-ink/70">
                            {PARAM_LABEL[k]}
                          </label>
                          {LONG.has(k) ? (
                            <textarea
                              id={`${s.id}-${k}`}
                              rows={6}
                              className={field}
                              value={String(s.params[k] ?? "")}
                              onChange={(e) => setParam(s.id, k, e.target.value)}
                            />
                          ) : (
                            <input
                              id={`${s.id}-${k}`}
                              className={field}
                              value={String(s.params[k] ?? "")}
                              onChange={(e) => setParam(s.id, k, e.target.value)}
                            />
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </li>
            );
          })}
        </ol>

        {hasPlaceholders && (
          <p className="mt-4 text-sm text-ink/60">
            Text like {"{{s1.url}}"} is replaced with the real link once that step has run.
          </p>
        )}

        {error && (
          <p role="alert" className="mt-4 rounded-lg bg-bad/10 px-3 py-2 text-sm text-bad">{error}</p>
        )}

        <div className="mt-6 flex flex-wrap justify-end gap-3">
          <button
            type="button"
            onClick={onDiscard}
            className="rounded-xl border border-line px-4 py-2.5 text-sm font-medium hover:border-ink/30 focus-visible:ring-2 focus-visible:ring-brand/40"
          >
            Discard plan
          </button>
          <button
            type="button"
            onClick={approve}
            disabled={running}
            className="rounded-xl bg-brand px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand/90 focus-visible:ring-2 focus-visible:ring-brand/50 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:bg-ink/20"
          >
            {running ? "Another workflow is running" : "Run this plan"}
          </button>
        </div>
      </div>
    </section>
  );
}