export const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function json(res) {
  if (!res.ok) {
    let detail;
    try {
      detail = (await res.json()).detail;
    } catch {
      /* body was not JSON */
    }
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg).join(", ");
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return res.json();
}

const send = (method, path, body) =>
  fetch(`${API}${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).then(json);

export const getTemplates = () => fetch(`${API}/templates`).then(json);
export const getHistory = () => fetch(`${API}/workflows`).then(json);
export const getReport = (id) => fetch(`${API}/reports/${id}`).then(json);
export const eventsUrl = (id) => `${API}/workflows/${id}/events`;

export const startRun = (body) => send("POST", "/workflows/run", body);
export const previewPlan = (body) => send("POST", "/workflows/plan", body);

export const getSchedules = () => fetch(`${API}/schedules`).then(json);
export const createSchedule = (body) => send("POST", "/schedules", body);
export const toggleSchedule = (id, enabled) => send("PATCH", `/schedules/${id}`, { enabled });
export const deleteSchedule = (id) => send("DELETE", `/schedules/${id}`);
export const runScheduleNow = (id) => send("POST", `/schedules/${id}/run`, {});