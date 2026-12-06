import { useEffect, useState } from "react";
import { createSchedule, getTemplates, previewPlan, startRun } from "./api";
import Composer from "./components/Composer";
import History from "./components/History";
import Logo from "./components/Logo";
import PlanPreview from "./components/PlanPreview";
import RunPanel from "./components/RunPanel";
import Schedules from "./components/Schedules";

export default function App() {
  const [templates, setTemplates] = useState([]);
  const [serverError, setServerError] = useState("");
  const [runId, setRunId] = useState(null);
  const [runningId, setRunningId] = useState(null);
  const [preview, setPreview] = useState(null); // {request, steps} while the user reviews a plan
  const [historyKey, setHistoryKey] = useState(0);
  const [scheduleKey, setScheduleKey] = useState(0);

  useEffect(() => {
    getTemplates()
      .then(setTemplates)
      .catch(() => setServerError("Can't reach the WorkflowWeaver server. Start the backend on port 8000, then refresh."));
  }, []);

  function showRun(id) {
    setPreview(null);
    setRunId(id);
    setRunningId(id);
  }

  async function handleRun(body) {
    const { run_id } = await startRun(body); // errors bubble up to the form
    showRun(run_id);
  }

  async function handlePreview(body) {
    const plan = await previewPlan(body);
    setPreview(plan);
    setRunId(null);
  }

  async function handleApprove() {
    const { run_id } = await startRun({ request: preview.request, plan: preview.steps });
    showRun(run_id);
  }

  async function handleSchedule(body) {
    await createSchedule(body);
    setScheduleKey((k) => k + 1);
  }

  function handleFinish(id) {
    setRunningId((cur) => (cur === id ? null : cur));
    setHistoryKey((k) => k + 1);
    setScheduleKey((k) => k + 1); // refreshes the "last run" status on schedules
  }

  function selectHistory(id) {
    setPreview(null);
    setRunId(id);
  }

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-line bg-white/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center gap-3 px-5 py-3">
          <Logo />
          <div>
            <h1 className="font-display text-xl font-bold leading-none">WorkflowWeaver</h1>
            <p className="mt-1 text-sm text-ink/60">Describe a process once. Your tools handle the rest.</p>
          </div>
        </div>
      </header>

      {serverError && (
        <p role="alert" className="mx-auto mt-4 max-w-7xl rounded-lg bg-bad/10 px-5 py-3 text-sm text-bad">{serverError}</p>
      )}

      <main className="mx-auto grid max-w-7xl gap-6 px-5 py-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <div className="space-y-6">
          <Composer
            templates={templates}
            running={!!runningId}
            onRun={handleRun}
            onPreview={handlePreview}
            onSchedule={handleSchedule}
          />
          <Schedules refreshKey={scheduleKey} onRunStarted={showRun} />
          <History refreshKey={historyKey} activeId={runId} onSelect={selectHistory} />
        </div>

        {preview ? (
          <div>
            <PlanPreview
              preview={preview}
              running={!!runningId}
              onChange={(steps) => setPreview({ ...preview, steps })}
              onRun={handleApprove}
              onDiscard={() => setPreview(null)}
            />
          </div>
        ) : runId ? (
          <div>
            <RunPanel key={runId} runId={runId} onFinish={handleFinish} />
          </div>
        ) : (
          <section className="rounded-2xl border border-dashed border-ink/25 px-8 py-14 text-center">
            <h2 className="font-display text-xl font-bold">Your run will appear here</h2>
            <p className="mx-auto mt-2 max-w-md text-sm text-ink/65">
              Describe a workflow or pick a template. You can preview the plan before anything runs, press Run
              workflow to go straight ahead, or schedule it to repeat.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-2 text-sm font-medium">
              <span className="rounded-full px-3 py-1 text-white" style={{ background: "#2B2F3A" }}>Notion pages</span>
              <span className="rounded-full px-3 py-1 text-white" style={{ background: "#0F9D6B" }}>Drive files</span>
              <span className="rounded-full px-3 py-1 text-white" style={{ background: "#6264A7" }}>Teams messages</span>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}