"""Pre-built workflow templates. Each has form fields and a prompt that becomes the agent's request."""

TEMPLATES = [
    {
        "id": "meeting-to-tasks",
        "name": "Meeting to Tasks",
        "description": "Turn meeting notes into a Notion page with action items, archive the notes in Drive, and notify Teams.",
        "icon": "📝",
        "fields": [
            {"key": "meeting_title", "label": "Meeting title", "type": "text",
             "placeholder": "Weekly product sync", "required": True},
            {"key": "meeting_notes", "label": "Meeting notes", "type": "textarea",
             "placeholder": "Paste your notes here...", "required": True},
        ],
        "prompt": (
            "Take the meeting notes below and create a Notion page titled '{meeting_title}' containing a short "
            "summary, the decisions made, and a list of action items (each with an owner and due date where "
            "mentioned). Store the full notes as a Markdown file in Google Drive, and post a summary with the "
            "Notion link to Microsoft Teams.\n\nMeeting notes:\n{meeting_notes}"
        ),
    },
    {
        "id": "sprint-planning",
        "name": "Sprint Planning",
        "description": "Create a sprint plan page in Notion, save the backlog to Drive, and announce the sprint on Teams.",
        "icon": "🏃",
        "fields": [
            {"key": "sprint_name", "label": "Sprint name", "type": "text",
             "placeholder": "Sprint 24", "required": True},
            {"key": "goals", "label": "Sprint goals", "type": "textarea",
             "placeholder": "What should this sprint achieve?", "required": True},
            {"key": "backlog", "label": "Backlog items", "type": "textarea",
             "placeholder": "One item per line, with owner if known", "required": True},
        ],
        "prompt": (
            "Create a Notion sprint plan page titled '{sprint_name}' with the sprint goals and the committed "
            "backlog items (include owners where given). Save the backlog as a Markdown file in Google Drive, "
            "and post a sprint kickoff summary with the Notion link to Microsoft Teams.\n\n"
            "Sprint goals:\n{goals}\n\nBacklog:\n{backlog}"
        ),
    },
    {
        "id": "incident-response",
        "name": "Incident Response",
        "description": "Log an incident report in Notion, save a postmortem draft to Drive, and alert the Teams channel.",
        "icon": "🚨",
        "fields": [
            {"key": "incident_title", "label": "Incident title", "type": "text",
             "placeholder": "Checkout API outage", "required": True},
            {"key": "severity", "label": "Severity", "type": "text",
             "placeholder": "SEV-2", "required": True},
            {"key": "description", "label": "What happened", "type": "textarea",
             "placeholder": "Impact, affected systems, current status", "required": True},
            {"key": "timeline", "label": "Timeline (optional)", "type": "textarea",
             "placeholder": "10:05 alert fired...", "required": False},
        ],
        "prompt": (
            "Create a Notion incident report page titled '{incident_title}' (severity {severity}) with a "
            "summary, impact, timeline and next steps. Save a postmortem draft as a Markdown file in Google "
            "Drive, and post an incident alert with the Notion link to Microsoft Teams.\n\n"
            "Description:\n{description}\n\nTimeline:\n{timeline}"
        ),
    },
]


class _Blank(dict):
    def __missing__(self, key):  # optional fields left empty render as ""
        return ""


def get_template(template_id: str) -> dict | None:
    return next((t for t in TEMPLATES if t["id"] == template_id), None)


def render(template: dict, inputs: dict) -> str:
    """Fill the template's prompt with the user's form values."""
    missing = [f["label"] for f in template["fields"]
               if f.get("required") and not str(inputs.get(f["key"], "")).strip()]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")
    return template["prompt"].format_map(_Blank({k: str(v) for k, v in inputs.items()}))