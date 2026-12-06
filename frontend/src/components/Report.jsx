import { TOOLS } from "../derive";

const SUMMARY = {
  success: "Every step finished.",
  rolled_back:
    "A step failed, so WorkflowWeaver undid the pages and files it had created and posted a notice to Teams. Teams messages can't be recalled.",
  failed: "The workflow couldn't finish. See the details below.",
};

function download(report) {
  const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `workflow-report-${report.run_id}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
}

export default function Report({ report }) {
  return (
    <div className="mt-6 rounded-xl border border-line bg-paper/60 px-4 py-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-display text-base font-bold">Execution report</h3>
          <p className="mt-0.5 text-sm text-ink/70">
            {SUMMARY[report.status] || ""} Took {report.duration_seconds ?? "?"} seconds.
          </p>
        </div>
        <button
          type="button"
          onClick={() => download(report)}
          className="rounded-lg border border-line bg-white px-3 py-1.5 text-sm font-medium hover:border-ink/30 focus-visible:ring-2 focus-visible:ring-brand/40"
        >
          Download JSON
        </button>
      </div>

      {report.error && (
        <p className="mt-3 break-words rounded-lg bg-bad/10 px-3 py-2 text-sm text-bad">{report.error}</p>
      )}

      {report.steps?.length > 0 && (
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-ink/55">
              <tr>
                <th className="py-1.5 pr-3 font-medium">Step</th>
                <th className="py-1.5 pr-3 font-medium">Tool</th>
                <th className="py-1.5 pr-3 font-medium">Result</th>
                <th className="py-1.5 font-medium">Attempts</th>
              </tr>
            </thead>
            <tbody>
              {report.steps.map((s) => (
                <tr key={s.id} className="border-t border-line align-top">
                  <td className="py-2 pr-3">{s.description}</td>
                  <td className="py-2 pr-3" style={{ color: TOOLS[s.action]?.color }}>
                    {TOOLS[s.action]?.name || s.action}
                  </td>
                  <td className="py-2 pr-3">
                    {s.status === "success" && s.output?.url ? (
                      <a href={s.output.url} target="_blank" rel="noreferrer" className="text-brand hover:underline">
                        Done, open
                      </a>
                    ) : (
                      <span className={s.status === "failed" ? "text-bad" : ""}>
                        {s.status === "success" ? "Done" : s.status}
                      </span>
                    )}
                  </td>
                  <td className="py-2 tabular-nums">{s.attempts ?? "–"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {report.rolled_back?.length > 0 && (
        <div className="mt-4">
          <h4 className="text-sm font-semibold">Rolled back</h4>
          <ul className="mt-1 space-y-1 text-sm">
            {report.rolled_back.map((r) => (
              <li key={r.id}>
                {r.type === "notion_page" ? "Notion page" : "Drive file"} was{" "}
                {r.rollback === "reversed" ? "removed" : <span className="text-bad">not removed ({r.error})</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}