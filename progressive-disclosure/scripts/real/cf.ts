// A small client for the Cloudflare REST API on the eval account, for seeding, checks and resets.
// The token and account ID come from an env file: CLOUDFLARE_EVAL_API_TOKEN and CLOUDFLARE_EVAL_ACCOUNT_ID.
import { readFileSync } from 'node:fs'

export const API_BASE = 'https://api.cloudflare.com/client/v4'
export const DEFAULT_ENV = 'C:/Users/johnn/OneDrive/Documents/GitHub/_research/research-hub/mcp/tool-schemas/companion-space/.env'

export interface Creds { token: string; accountId: string }

/**
 * The only account these scripts may touch. A reset deletes every resource the token can reach, so the account is fixed
 * here and checked twice: the env file must name it, and the token must see exactly this account and no other.
 */
export const EVAL_ACCOUNT = { id: '39b7bc8567d33c870d4de81c0fc66a04', name: "Ola@dandeliongold.com's Account" }

export function loadCreds(envPath = process.env.REAL_ENV ?? DEFAULT_ENV): Creds {
  // The environment wins over the file, so a container or another machine needs no file.
  const fromEnv = { token: process.env.CLOUDFLARE_EVAL_API_TOKEN, accountId: process.env.CLOUDFLARE_EVAL_ACCOUNT_ID }
  if (fromEnv.token && fromEnv.accountId) {
    if (fromEnv.accountId !== EVAL_ACCOUNT.id) throw new Error(`CLOUDFLARE_EVAL_ACCOUNT_ID is not the eval account (${EVAL_ACCOUNT.id})`)
    return { token: fromEnv.token, accountId: fromEnv.accountId }
  }
  const env = Object.fromEntries(
    readFileSync(envPath, 'utf8').split(/\r?\n/).filter((l) => l.includes('=') && !l.startsWith('#')).map((l) => {
      const i = l.indexOf('=')
      return [l.slice(0, i).trim(), l.slice(i + 1).trim()]
    })
  )
  const token = env.CLOUDFLARE_EVAL_API_TOKEN, accountId = env.CLOUDFLARE_EVAL_ACCOUNT_ID
  if (!token || !accountId) throw new Error(`CLOUDFLARE_EVAL_API_TOKEN and CLOUDFLARE_EVAL_ACCOUNT_ID must be set in ${envPath}`)
  if (accountId !== EVAL_ACCOUNT.id) throw new Error(`CLOUDFLARE_EVAL_ACCOUNT_ID is not the eval account (${EVAL_ACCOUNT.id})`)
  return { token, accountId }
}

export interface Part { name: string; filename?: string; content_type: string; value: unknown }

export interface Response { status: number; json: any; text: string }

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

export class Cf {
  constructor(readonly creds: Creds) {}

  private verified = false
  /** Throws unless the token sees exactly the eval account. Checked once per process, before the first change. */
  async verifyEvalAccount(): Promise<void> {
    if (this.verified) return
    const r = await fetch(API_BASE + '/accounts', { headers: { authorization: `Bearer ${this.creds.token}` } })
    const accounts = ((await r.json()) as { result?: { id: string; name: string }[] }).result ?? []
    if (accounts.length !== 1 || accounts[0]!.id !== EVAL_ACCOUNT.id || accounts[0]!.name !== EVAL_ACCOUNT.name)
      throw new Error(`refusing: the token sees ${accounts.length} account(s), not only the eval account`)
    this.verified = true
  }

  /** `path` may start with /accounts/{account_id}; the placeholder is filled in. */
  url(path: string) { return API_BASE + path.replaceAll('{account_id}', this.creds.accountId) }

  async call(method: string, path: string, body?: unknown, opts: { multipart?: boolean } = {}): Promise<Response> {
    if (method !== 'GET') await this.verifyEvalAccount()
    const named = /^\/accounts\/([^/?]+)/.exec(path)?.[1]
    if (named && named !== '{account_id}' && named !== this.creds.accountId) throw new Error(`refusing: ${path} names another account`)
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
