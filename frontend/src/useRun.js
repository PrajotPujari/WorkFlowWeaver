import { useEffect, useState } from "react";
import { eventsUrl, getReport } from "./api";

/** Streams events for a run over SSE; fetches the final report when the stream ends. */
export function useRun(runId) {
  const [events, setEvents] = useState([]);
  const [report, setReport] = useState(null);
  const [connError, setConnError] = useState("");

  useEffect(() => {
    if (!runId) return;
    setEvents([]);
    setReport(null);
    setConnError("");

    let closed = false;
    let timer;
    let tries = 0;

    const loadReport = async () => {
      try {
        const r = await getReport(runId);
        if (!closed) setReport(r);
      } catch {
        // 409 means "still running"; keep polling for a while, then give up
        if (!closed && ++tries < 60) timer = setTimeout(loadReport, 2000);
      }
    };

    const es = new EventSource(eventsUrl(runId));
    es.onmessage = (msg) => {
      const ev = JSON.parse(msg.data);
      if (ev.type === "stream_end") {
        es.close();
        loadReport();
        return;
      }
      setEvents((prev) => [...prev, ev]);
    };
    es.onerror = () => {
      // Close instead of letting EventSource auto-reconnect (the server would replay every event)
      es.close();
      setConnError("The live connection closed. Checking for the final report.");
      loadReport();
    };

    return () => {
      closed = true;
      es.close();
      clearTimeout(timer);
    };
  }, [runId]);

  return { events, report, connError };
}