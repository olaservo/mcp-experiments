import type { McpServer, ServerContext, Tool } from '@modelcontextprotocol/server'
import { SKILLS_EXTENSION_ID, SKILLS_GET_METHOD, SKILLS_LIST_METHOD, type SkillsExtension } from '@modelcontextprotocol/server/ext/skills'
import { ProtocolError } from '@modelcontextprotocol/server'

/**
 * Skills revision 2 as prototyped in progressive-disclosure-wg#26 (sdk/python/mcp_skills_v2 at fa4b96b), on SDK 2.4.0.
 * `skills/get` returns the skill's tools beside it, and tools/list leaves them out for a client that declared revision 2.
 * Only tools are served here. The prototype also covers resources and resource templates.
 */
export const REVISION = '2'
const CLIENT_CAPABILITIES_META_KEY = 'io.modelcontextprotocol/clientCapabilities'

/** Whether the client declared revision 2 on this request (2026-07-28 per-request capabilities). */
export function clientHasRevision2(ctx: ServerContext): boolean {
  const envelope = ctx.mcpReq.envelope as Record<string, unknown> | undefined
  const caps = envelope?.[CLIENT_CAPABILITIES_META_KEY] as { extensions?: Record<string, { revision?: unknown }> } | undefined
  return caps?.extensions?.[SKILLS_EXTENSION_ID]?.revision === REVISION
}

/** Attaches `skills` with the tools of each one, by the skill's URI. As in the prototype, a client without revision 2 is refused. */
export function attachSkillsV2(mcp: McpServer, skills: SkillsExtension, tools: ReadonlyMap<string, readonly Tool[]>): void {
  const { server } = mcp
  const set = server.setRequestHandler.bind(server) as (...args: unknown[]) => void
  // The library has no hook on a skill's result, so its two handlers are wrapped as it registers them.
  server.setRequestHandler = ((method: string, schemas: unknown, handler: (params: { uri: string }, ctx: ServerContext) => unknown) => {
    if (method !== SKILLS_LIST_METHOD && method !== SKILLS_GET_METHOD) return set(method, schemas, handler)
    set(method, schemas, async (params: { uri: string }, ctx: ServerContext) => {
      if (!clientHasRevision2(ctx)) throw new ProtocolError(-32601, 'Skills revision 2 required')
      const result = (await handler(params, ctx)) as object
      const own = method === SKILLS_GET_METHOD ? tools.get(params.uri) : undefined
      return own?.length ? { ...result, tools: own } : result
    })
  }) as typeof server.setRequestHandler
  try { skills.attach(mcp) } finally { delete (server as { setRequestHandler?: unknown }).setRequestHandler }
  const settings = (server.getCapabilities().extensions?.[SKILLS_EXTENSION_ID] ?? {}) as object
  server.registerCapabilities({ extensions: { ...server.getCapabilities().extensions, [SKILLS_EXTENSION_ID]: { ...settings, revision: REVISION } } })
}
