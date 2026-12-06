export const TOOLS = {
  notion_create_page: { name: "Notion", color: "#2B2F3A" },
  drive_create_file: { name: "Google Drive", color: "#0F9D6B" },
  teams_post_message: { name: "Teams", color: "#6264A7" },
};

export const STATUS = {
  running: { label: "Running", cls: "bg-brand-soft text-brand" },
  success: { label: "Completed", cls: "bg-ok/10 text-ok" },
  rolled_back: { label: "Rolled back", cls: "bg-warn/10 text-warn" },
  failed: { label: "Failed", cls: "bg-bad/10 text-bad" },
};

/** Rebuild step states from the event stream. Pure function, so it also works on a saved report's events. */
export function deriveRun(events) {
  const run = { phase: "planning", steps: [], rollback: [], notes: [], finalStatus: null };
  const byId = {};

  for (const ev of events) {
    const step = ev.step_id ? byId[ev.step_id] : null;
    switch (ev.type) {
      case "plan":
        if (ev.steps) {
          run.phase = "running";
          run.steps = ev.steps.map((s) => ({
            id: s.id, action: s.action, description: s.description, critical: s.critical,
            status: "pending", attempt: 0, error: null, output: null,
          }));
          run.steps.forEach((s) => (byId[s.id] = s));
        }
        break;
      case "step_start":
        if (step) { step.status = "running"; step.attempt = ev.attempt; }
        break;
      case "step_error":
        if (step) { step.status = "error"; step.error = ev.message.replace(/^Step \w+ failed: /, ""); }
        break;
      case "retry": {
        const failing = run.steps.find((s) => s.status === "error");
        if (failing) failing.status = "retrying";
        break;
      }
      case "step_done":
        if (step) { step.status = "done"; step.output = ev.output; step.error = null; }
        break;
      case "step_skipped":
        if (step) step.status = "skipped";
        break;
      case "rollback_start":
        run.phase = "rollback";
        break;
      case "rollback_step":
      case "rollback_error":
        run.rollback.push(ev);
        break;
      case "error":
        run.notes.push(ev.message);
        break;
      case "done":
        run.finalStatus = ev.status;
        run.phase = "finished";
        run.steps.forEach((s) => {
          if (s.status === "error" || s.status === "retrying") s.status = "failed";
          if (s.status === "pending") s.status = "notrun";
        });
        break;
      default:
    }
  }
  return run;
}