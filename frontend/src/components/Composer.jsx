import { useState } from "react";
import ScheduleForm from "./ScheduleForm";

const field =
  "w-full rounded-lg border border-line bg-white px-3 py-2 text-sm placeholder:text-ink/40 " +
  "focus:border-brand focus:outline-none focus-visible:ring-2 focus-visible:ring-brand/30";

const EXAMPLE =
  "Take today's meeting notes, create a Notion page with the action items, save the notes to Google Drive, " +
  "and post a summary to Teams.\n\nNotes:\n- ";

export default function Composer({ templates, running, onRun, onPreview, onSchedule }) {
  const [mode, setMode] = useState("describe");
  const [text, setText] = useState("");
  const [tplId, setTplId] = useState(null);
  const [inputs, setInputs] = useState({});
  const [error, setError] = useState("");
  const [planning, setPlanning] = useState(false);

  const tpl = templates.find((t) => t.id === tplId);
  const filled =
    mode === "describe"
      ? text.trim().length >= 10
      : !!tpl && tpl.fields.filter((f) => f.required).every((f) => (inputs[f.key] || "").trim());
  const payload = () =>
    mode === "describe" ? { request: text } : { template_id: tplId, inputs };

  async function guarded(fn) {
    setError("");
    try {
      await fn();
    } catch (err) {
      setError(err.message);
    }
  }

  const run = (e) => {
    e.preventDefault();
    return guarded(() => onRun(payload()));
  };
  const preview = async () => {
    setPlanning(true);
    await guarded(() => onPreview(payload()));
    setPlanning(false);
  };

  const tab = (id, label) => (
    <button
      type="button"
      role="tab"
      aria-selected={mode === id}
      onClick={() => setMode(id)}
      className={
        "rounded-full px-4 py-1.5 text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-brand/40 " +
        (mode === id ? "bg-ink text-white" : "text-ink/70 hover:bg-paper")
      }
    >
      {label}
    </button>
  );

  return (
    <section className="rounded-2xl border border-line bg-white">
      <div className="border-b border-line px-5 py-4">
        <h2 className="font-display text-lg font-bold">New workflow</h2>
        <div role="tablist" className="mt-3 flex gap-1">
          {tab("describe", "Describe it")}
          {tab("template", "Start from a template")}
        </div>
      </div>

      <form onSubmit={run} className="space-y-4 px-5 py-5">
        {mode === "describe" ? (
          <div>
            <label htmlFor="request" className="mb-1.5 block text-sm font-medium">What should happen?</label>
            <textarea
              id="request"
              rows={8}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Describe the process in plain English. Paste any notes or requirements below it."
              className={field}
            />
            <button type="button" onClick={() => setText(EXAMPLE)} className="mt-2 text-sm font-medium text-brand hover:underline">
              Use an example
            </button>
          </div>
        ) : (
          <>
            <div className="space-y-2">
              {templates.map((t) => (
                <button
                  type="button"
                  key={t.id}
                  onClick={() => { setTplId(t.id); setInputs({}); setError(""); }}
                  aria-pressed={tplId === t.id}
                  className={
                    "flex w-full items-start gap-3 rounded-xl border px-4 py-3 text-left transition-colors focus-visible:ring-2 focus-visible:ring-brand/40 " +
                    (tplId === t.id ? "border-brand bg-brand-soft" : "border-line hover:border-ink/30")
                  }
                >
                  <span className="text-xl leading-none" aria-hidden="true">{t.icon}</span>
                  <span>
                    <span className="block text-sm font-semibold">{t.name}</span>
                    <span className="block text-sm text-ink/65">{t.description}</span>
                  </span>
                </button>
              ))}
            </div>

            {tpl && (
              <div className="space-y-3 border-t border-line pt-4">
                {tpl.fields.map((f) => (
                  <div key={f.key}>
                    <label htmlFor={f.key} className="mb-1.5 block text-sm font-medium">{f.label}</label>
                    {f.type === "textarea" ? (
                      <textarea id={f.key} rows={5} className={field} placeholder={f.placeholder}
                        value={inputs[f.key] || ""} onChange={(e) => setInputs({ ...inputs, [f.key]: e.target.value })} />
                    ) : (
                      <input id={f.key} className={field} placeholder={f.placeholder}
                        value={inputs[f.key] || ""} onChange={(e) => setInputs({ ...inputs, [f.key]: e.target.value })} />
                    )}
                  </div>
                ))}
              </div>
            )}
          </>
        )}

        {error && (
          <p role="alert" className="rounded-lg bg-bad/10 px-3 py-2 text-sm text-bad">{error}</p>
        )}

        <div className="grid grid-cols-2 gap-3">
          <button
            type="button"
            onClick={preview}
            disabled={!filled || planning}
            className="rounded-xl border border-ink px-4 py-3 text-sm font-semibold hover:bg-ink hover:text-white focus-visible:ring-2 focus-visible:ring-brand/40 disabled:cursor-not-allowed disabled:border-ink/20 disabled:text-ink/40 disabled:hover:bg-white disabled:hover:text-ink/40"
          >
            {planning ? "Planning" : "Preview plan"}
          </button>
          <button
            type="submit"
            disabled={!filled || running}
            className="rounded-xl bg-brand px-4 py-3 text-sm font-semibold text-white hover:bg-brand/90 focus-visible:ring-2 focus-visible:ring-brand/50 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:bg-ink/20"
          >
            {running ? "Workflow running" : "Run workflow"}
          </button>
        </div>

        <details className="rounded-xl border border-line px-4 py-3">
          <summary className="cursor-pointer text-sm font-medium">Run this on a schedule instead</summary>
          <ScheduleForm ready={filled} onSave={(sched) => onSchedule({ ...payload(), ...sched })} />
        </details>
      </form>
    </section>
  );
}