import { useEffect, useState } from "react";
import { deleteSchedule, getSchedules, runScheduleNow, toggleSchedule } from "../api";
import { STATUS } from "../derive";

const fmt = (t) =>
  new Date(t * 1000).toLocaleString([], { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

function describe(s) {
  if (s.kind === "interval") return `Every ${s.interval_minutes} minute${s.interval_minutes === 1 ? "" : "s"}`;
  if (s.kind === "daily") return `Every day at ${s.time_of_day} (server time)`;
  return `Once, ${s.run_at ? fmt(s.run_at) : ""}`;
}

export default function Schedules({ refreshKey, onRunStarted }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  const load = () => getSchedules().then(setItems).catch(() => setItems([]));

  useEffect(() => {
    load();
    const t = setInterval(load, 15000); // pick up scheduled runs that happened in the background
    return () => clearInterval(t);
  }, [refreshKey]);

  async function act(fn) {
    setError("");
    try {
      await fn();
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!items.length) return null;

  const btn =
    "rounded-lg border border-line px-2.5 py-1 text-xs font-medium hover:border-ink/30 focus-visible:ring-2 focus-visible:ring-brand/40";

  return (
    <section className="rounded-2xl border border-line bg-white">
      <h2 className="border-b border-line px-5 py-4 font-display text-lg font-bold">Scheduled workflows</h2>
      {error && <p role="alert" className="mx-5 mt-3 rounded-lg bg-bad/10 px-3 py-2 text-sm text-bad">{error}</p>}
      <ul className="divide-y divide-line">
        {items.map((s) => {
          const chip = s.last_status ? STATUS[s.last_status] || STATUS.failed : null;
          const next = s.enabled && s.next_run ? `Next run ${fmt(s.next_run)}` : s.kind === "once" ? "Already ran" : "Paused";
          return (
            <li key={s.id} className="px-5 py-3">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold">{s.name}</p>
                  <p className="text-sm text-ink/65">{describe(s)}</p>
                  <p className="text-xs text-ink/55">{next}</p>
                </div>
                {chip && (
                  <span className={"shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold " + chip.cls}>
                    Last run: {chip.label.toLowerCase()}
                  </span>
                )}
              </div>
              <div className="mt-2 flex flex-wrap gap-2">
                <button type="button" className={btn}
                  onClick={() => act(async () => { const { run_id } = await runScheduleNow(s.id); onRunStarted(run_id); })}>
                  Run now
                </button>
                <button type="button" className={btn} onClick={() => act(() => toggleSchedule(s.id, !s.enabled))}>
                  {s.enabled ? "Pause" : "Resume"}
                </button>
                <button type="button" className={btn + " text-bad"}
                  onClick={() => window.confirm(`Delete "${s.name}"?`) && act(() => deleteSchedule(s.id))}>
                  Delete
                </button>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}