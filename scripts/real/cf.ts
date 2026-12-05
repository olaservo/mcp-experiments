// A small client for the Cloudflare REST API on the eval account, for seeding, checks and resets.
// The token and account ID come from an env file: CLOUDFLARE_EVAL_API_TOKEN and CLOUDFLARE_EVAL_ACCOUNT_ID.
import { readFileSync } from 'node:fs'

export const API_BASE = 'https://api.cloudflare.com/client/v4'
export const DEFAULT_ENV = 'C:/Users/johnn/OneDrive/Documents/GitHub/_research/research-hub/mcp/tool-schemas/companion-space/.env'

export interface Creds { token: string; accountId: string }

export function loadCreds(envPath = process.env.REAL_ENV ?? DEFAULT_ENV): Creds {
  const env = Object.fromEntries(
    readFileSync(envPath, 'utf8').split(/\r?\n/).filter((l) => l.includes('=') && !l.startsWith('#')).map((l) => {
      const i = l.indexOf('=')
      return [l.slice(0, i).trim(), l.slice(i + 1).trim()]
    })
  )
  const token = env.CLOUDFLARE_EVAL_API_TOKEN, accountId = env.CLOUDFLARE_EVAL_ACCOUNT_ID
  if (!token || !accountId) throw new Error(`CLOUDFLARE_EVAL_API_TOKEN and CLOUDFLARE_EVAL_ACCOUNT_ID must be set in ${envPath}`)
  return { token, accountId }
}

export interface Part { name: string; filename?: string; content_type: string; value: unknown }

export interface Response { status: number; json: any; text: string }

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

export class Cf {
  constructor(readonly creds: Creds) {}

  /** `path` may start with /accounts/{account_id}; the placeholder is filled in. */
  url(path: string) { return API_BASE + path.replaceAll('{account_id}', this.creds.accountId) }

  async call(method: string, path: string, body?: unknown, opts: { multipart?: boolean } = {}): Promise<Response> {
    const headers: Record<string, string> = { authorization: `Bearer ${this.creds.token}` }
    let payload: BodyInit | undefined
    if (opts.multipart) {
      const form = new FormData()
      for (const part of (body as { parts: Part[] }).parts) {
        const value = typeof part.value === 'string' ? part.value : JSON.stringify(part.value)
        form.append(part.name, new Blob([value], { type: part.content_type }), part.filename ?? part.name)
      }
      payload = form
    } else if (body !== undefined && method !== 'GET' && method !== 'HEAD') {
      payload = typeof body === 'string' ? body : JSON.stringify(body)
      headers['content-type'] = typeof body === 'string' ? 'text/plain' : 'application/json'
    }
    for (let attempt = 0; ; attempt++) {
      const res = await fetch(this.url(path), { method, headers, body: payload })
      const text = await res.text()
      if (res.status === 429 && attempt < 5) {
        await sleep(1000 * Number(res.headers.get('retry-after') ?? 2 ** attempt * 5))
        continue
      }
      let json: any
      try { json = JSON.parse(text) } catch { json = undefined }
      return { status: res.status, json, text }
    }
  }

  /** Like call, but throws unless the response is 2xx. Returns the parsed body, or the text for a raw body. */
  async ok(method: string, path: string, body?: unknown, opts: { multipart?: boolean } = {}): Promise<any> {
    const r = await this.call(method, path, body, opts)
    if (r.status < 200 || r.status >= 300) throw new Error(`${method} ${path} -> ${r.status} ${r.text.slice(0, 400)}`)
    return r.json ?? r.text
  }

  /** All pages of a list endpoint's `result`. */
  async list(path: string, perPage = 100): Promise<any[]> {
    const out: any[] = []
    for (let page = 1; ; page++) {
      const sep = path.includes('?') ? '&' : '?'
      const j = await this.ok('GET', `${path}${sep}page=${page}&per_page=${perPage}`)
      const result = Array.isArray(j.result) ? j.result : []
      out.push(...result)
      const info = j.result_info
      if (!info || result.length < perPage || (info.total_pages && page >= info.total_pages)) return out
    }
  }
}
