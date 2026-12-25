"""Compares our server's Skills revision 2 with the working group's Python prototype, over the wire. Calls no model.

Runs in the image, with the database, the Toolbox and server.mjs started as trial.py starts them:
  python wire_check.py http://127.0.0.1:3020/shop/skills2/mcp
"""

import asyncio
import sys

from mcp import Client
from mcp.extensions.skills.client import SkillsClientExtension
from mcp.shared.exceptions import MCPError
from mcp_skills_v2 import MCPServer, Skill, Skills, SkillsV2ClientExtension

failed = []


def check(name: str, ok: bool) -> None:
    print("ok  " if ok else "FAIL", name)
    if not ok:
        failed.append(name)


async def look(target) -> dict:
    """What a client with revision 2, and one with today's skills, get from a server. Values that differ by content are left out."""
    seen = {}
    async with Client(target, extensions=[SkillsV2ClientExtension()]) as client:
        api = client.extension(SkillsV2ClientExtension)
        skills = (await api.list_skills()).skills
        seen["listed"] = [t.name for t in (await client.list_tools()).tools]
        got = await api.get_skill(skills[0].uri)
        seen["result fields"] = sorted(k for k, v in got.model_dump(by_alias=True, exclude_none=True).items() if v and k in ("skill", "tools", "resources", "resourceTemplates"))
        seen["tool fields"] = sorted({"name", "description", "inputSchema"} & set(got.tools[0].model_dump(by_alias=True, exclude_none=True)))
        seen["file read and verified"] = bool((await api.read_file(got.skill)).text)
        seen["skill's tools"], seen["skills"] = [t.name for t in got.tools], skills
        seen["revision"] = client.server_capabilities.extensions["io.modelcontextprotocol/skills"].get("revision")
    async with Client(target, extensions=[SkillsClientExtension()]) as client:
        seen["listed for others"] = [t.name for t in (await client.list_tools()).tools]
        try:
            await client.extension(SkillsClientExtension).list_skills()
            seen["skills for others"] = "listed"
        except MCPError as error:
            seen["skills for others"] = error.code
    return seen


async def main() -> None:
    skill = Skill("sample", "A sample", "Do it.")
    prototype = MCPServer("prototype", extensions=[Skills(skill)])

    @skill.tool()
    def act(sql: str) -> str:
        """Act."""
        return sql

    ours, theirs = await look(sys.argv[1]), await look(prototype)
    for name in ("revision", "result fields", "tool fields", "file read and verified", "listed", "skills for others"):
        check(f"{name}: {ours[name]}", ours[name] == theirs[name])
    check("a client without revision 2 gets the full list of tools", theirs["listed for others"] == ["act"] and set(ours["skill's tools"]) < set(ours["listed for others"]))
    check(f"{len(ours['skills'])} skills, one for each group", len(ours["skills"]) == 29)
    sys.exit(bool(failed))


asyncio.run(main())
