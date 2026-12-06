import { useState } from "react";

const field =
  "w-full rounded-lg border border-line bg-white px-3 py-2 text-sm focus:border-brand focus:outline-none " +
  "focus-visible:ring-2 focus-visible:ring-brand/30";

export default function ScheduleForm({ ready, onSave }) {
  const [name, setName] = useState("");
  const [kind, setKind] = useState("daily");
  const [runAt, setRunAt] = useState("");
  const [minutes, setMinutes] = useState(60);
  const [timeOfDay, setTimeOfDay] = useState("09:00");
  const [msg, setMsg] = useState(null);

  async function save() {
    setMsg(null);
    try {
      await onSave({
        name,
        kind,
        // datetime-local has no timezone; new Date() reads it as this browser's local time
        run_at: kind === "once" && runAt ? new Date(runAt).getTime() / 1000 : null,
        interval_minutes: kind === "interval" ? Number(minutes) : null,
        time_of_day: kind === "daily" ? timeOfDay : null,
      });
      setMsg({ ok: true, text: "Schedule saved. You can manage it under Scheduled workflows." });
    } catch (err) {
      setMsg({ ok: false, text: err.message });
    }
  }

  return (
    <div
      className="space-y-3 pt-3"
      // These fields live inside the main form: Enter must not submit it (that would run the workflow)
      onKeyDown={(e) => {
        if (e.key === "Enter") e.preventDefault();
      }}
    >
      <div>
        <label htmlFor="sch-name" className="mb-1 block text-sm font-medium">Name</label>
        <input id="sch-name" className={field} value={name} placeholder="Monday standup notes"
               onChange={(e) => setName(e.target.value)} />
      </div>
      <div>
        <label htmlFor="sch-kind" className="mb-1 block text-sm font-medium">Repeat</label>
        <select id="sch-kind" className={field} value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="daily">Every day</option>
          <option value="interval">Every few minutes</option>
          <option value="once">Just once</option>
        </select>
      </div>

      {kind === "daily" && (
        <div>
          <label htmlFor="sch-time" className="mb-1 block text-sm font-medium">Time of day</label>
          <input id="sch-time" type="time" className={field} value={timeOfDay} onChange={(e) => setTimeOfDay(e.target.value)} />
          <p className="mt-1 text-xs text-ink/55">Uses the time on the computer running WorkflowWeaver.</p>
        </div>
      )}
      {kind === "interval" && (
        <div>
          <label htmlFor="sch-min" className="mb-1 block text-sm font-medium">Minutes between runs</label>
          <input id="sch-min" type="number" min="1" className={field} value={minutes} onChange={(e) => setMinutes(e.target.value)} />
        </div>
      )}
      {kind === "once" && (
        <div>
          <label htmlFor="sch-at" className="mb-1 block text-sm font-medium">Date and time</label>
          <input id="sch-at" type="datetime-local" className={field} value={runAt} onChange={(e) => setRunAt(e.target.value)} />
        </div>
      )}

      <p className="text-xs text-ink/55">
        Each run plans the workflow again from your description, so it always works from fresh content.
      </p>

      {msg && (
        <p role={msg.ok ? "status" : "alert"}
           className={"rounded-lg px-3 py-2 text-sm " + (msg.ok ? "bg-ok/10 text-ok" : "bg-bad/10 text-bad")}>
          {msg.text}
        </p>
      )}

      <button
        type="button"
        onClick={save}
        disabled={!ready}
        className="w-full rounded-xl border border-ink bg-white px-4 py-2.5 text-sm font-semibold hover:bg-ink hover:text-white focus-visible:ring-2 focus-visible:ring-brand/40 disabled:cursor-not-allowed disabled:border-ink/20 disabled:text-ink/40 disabled:hover:bg-white disabled:hover:text-ink/40"
      >
        Save schedule
      </button>
    </div>
  );
}