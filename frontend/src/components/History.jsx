import { useEffect, useState } from "react";
import { getHistory } from "../api";
import { STATUS } from "../derive";

export default function History({ refreshKey, activeId, onSelect }) {
  const [items, setItems] = useState([]);

  useEffect(() => {
    const load = () => getHistory().then(setItems).catch(() => setItems([]));
    load();
    const t = setInterval(load, 15000); // so scheduled runs show up without a refresh
    return () => clearInterval(t);
  }, [refreshKey]);

  if (!items.length) return null;

  return (
    <section className="rounded-2xl border border-line bg-white">
      <h2 className="border-b border-line px-5 py-4 font-display text-lg font-bold">Recent runs</h2>
      <ul className="max-h-80 divide-y divide-line overflow-auto">
        {items.map((r) => {
          const chip = STATUS[r.status] || STATUS.failed;
          return (
            <li key={r.run_id}>
              <button
                type="button"
                onClick={() => onSelect(r.run_id)}
                className={
                  "flex w-full items-start justify-between gap-3 px-5 py-3 text-left hover:bg-paper focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand/40 " +
                  (activeId === r.run_id ? "bg-brand-soft" : "")
                }
              >
                <span className="min-w-0">
                  {r.trigger === "scheduled" && (
                    <span className="mb-0.5 mr-2 inline-block rounded bg-paper px-1.5 py-0.5 text-xs font-medium text-ink/70">
                      Scheduled
                    </span>
                  )}
                  <span className="line-clamp-2 text-sm">{r.request}</span>
                </span>
                <span className={"shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold " + chip.cls}>{chip.label}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}