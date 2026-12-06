import asyncio
from app.tools import teams
from backend.app.tools import notion_rest


async def main():
    print("Testing Teams...")
    print(await teams.post_message("WorkflowWeaver test", "WorkflowWeaver is connected."))

    print("Testing Notion create + archive...")
    page = await notion_rest.create_page("WW connection test", "Line one\nLine two")
    print("Created:", page["url"])
    print(await notion_rest.archive_page(page["id"]))


asyncio.run(main())