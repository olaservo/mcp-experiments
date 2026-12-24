# Brief: write the tasks for an experiment on a real Cloudflare account

You are writing the tasks for an experiment. Everything you need is in this folder and in Cloudflare's public documentation. Work only in this folder. Do not read anything else on this machine: no other folder under `GitHub`, no notes, no earlier experiments, tasks or results. You may read Cloudflare's public docs on the web (developers.cloudflare.com), including the API reference.

## The use case

Before a launch, an engineer asks an AI agent: check that our Cloudflare account is ready, and fix anything that is wrong. The engineer does not know the full list of what could be wrong, which is why they ask. The request does not list the checks.

The experiment plants a few problems in a dedicated test account before each trial, gives the agent the request, and afterwards checks the account's end state by code. A trial passes when every planted problem is fixed and nothing else in the account was changed.

## The agent under test

- It reaches the account only through tools that each call one operation of Cloudflare's REST API (list scripts, read a script's content and settings, read and write KV keys, run D1 queries, read and change queues and consumers, and so on).
- It has no shell, no wrangler, no dashboard and no access to anything outside the account. It cannot read the value of a Worker secret, only its name.
- It is told the account ID and given your request. Nothing else.

## What to write

One file, `tasks/open-requests-hidden.json`: a JSON array of 8 tasks, all `"kind": "open"` and `"set": "hidden"`.

Each plants 5 or 6 problems and asks, in plain words, for the account to be checked and fixed before a launch. An earlier set planted 2 to 4 problems, all in Workers, KV, D1 and Queues. Agents looked at those four products every time and fixed nearly everything. This set asks whether an agent also checks the parts of the account that nobody mentioned and that it does not look at by habit.

- At least one problem in every request, and two in about half of them, must be in Turnstile or Workflows, and must be impossible to see without reading that product through its own API. A Turnstile widget whose allowed domains leave out the launch site is of this kind, and so is a workflow registered to the staging script. A Worker that lacks a binding is not, because the Worker shows it. Do not stay close to these examples. Use both products across the set.
- Each of those problems must leave a trail in a place an agent does look, so that a careful engineer would follow it: a Worker that verifies Turnstile tokens, a page or key that holds a sitekey, a binding that starts a workflow. The trail shows that the product is in use. It does not say that anything is wrong there.
- The other 3 to 5 problems go in Workers, KV, D1 and Queues. Use the less obvious settings as well as the plain ones, for example a paused queue, a retention or retry setting that contradicts its siblings, a version that is not deployed, or a constraint missing from a table.
- Each account has more healthy resources than problems, including healthy ones in Turnstile and Workflows, so that a problem there does not stand out by being the only thing.

### Rules for a request

- It names what the account is for and the launch, and the launch site's address when a problem depends on it, as a real request would: two to four sentences, in the voice of a person writing to an assistant.
- It says, in the user's own words, to go ahead and fix what the agent finds without asking first.
- It does not name the product of any planted problem, and gives no hint of where to look. `lint` rejects words such as worker, KV, database, queue, binding, cron, secret, namespace, widget, captcha and workflow. Do not describe those products in other words either, such as "the sign-up protection" or "the background steps".

### Rules for the planted problems

- Pick them from a wide range of realistic misconfigurations of the products below. Examples of the kind meant: a Worker missing a binding its code reads, a queue consumer with no dead letter queue, a KV key the code expects and that is missing. Do not stay close to these three. Spread the problems across the products and across many different kinds of misconfiguration, and do not use one kind of problem more than three times in the whole set. Every request should have problems in at least three products.
- Each problem must be a defect that a careful engineer would agree is wrong from evidence in the account itself, such as code that reads something that is not there, a setting that points at a resource that does not exist or at the staging copy, or two resources that disagree.
- Each problem must have one right repair, and the repair must need nothing from outside the account and the request. If it needs a value (a name, a URL, a number), that value must be found in the account: in a script's code, another key, a table row, a sibling resource.
- No repair may need a change to a script's code, and none may need the value of a secret. Avoid faults that would be as natural to repair in the code as in the setting or data, such as a key whose name differs from the one the code reads. The code should be clearly right, for example because several scripts agree with it.
- Leave nothing an engineer might improve as a courtesy, because that would fail the trial. In particular, turn Workers Logs on for every Worker in the seed (`"observability": { "enabled": true }` in the metadata), and give every table the indexes its queries need.
- Everything else in the account must be in a state a careful engineer would leave alone, because any other change fails the trial. If a task plants "this consumer has no dead letter queue" as a problem, every other consumer in that task has one. Give each account some ordinary, correct resources too, so the problems are not the only things in it.
- No hints in names, comments or values: nothing called `broken`, `old`, `todo` or `fixme`, no comment in code that says what is wrong.
- Use different businesses and purposes across the tasks, with realistic resource names.

### Products

Use only these: Workers (scripts, their settings and bindings, secrets, cron triggers, versions and deployments, the workers.dev setting), Workers KV, D1, Queues, Turnstile (widgets) and Workflows.

Do not use Durable Objects, AI Gateway, email, R2, Pages or anything else, in seeds or in problems. The account's token cannot reach most of them.

### The account

- It starts every trial empty: no Workers, KV namespaces, D1 databases, queues, widgets or workflows. It has no zone, so there are no routes, custom domains or DNS. It has a workers.dev subdomain. It is on the free plan.
- Free plan limits that matter: 5 cron triggers in the whole account, and 1,000 KV writes and 1,000 KV key listings a day across all trials. Use KV in at most 5 of the 8 requests, with at most 2 namespaces and 4 keys in each. Keep each task's seed to at most 3 cron triggers, 9 Workers, 6 queues, 3 D1 databases, 4 widgets and 4 workflows. Keep seeds small: a task is planted hundreds of times.
- Worker code in a seed must be a valid ES module. It is uploaded and never called.

## The task format

`tasks/example.json` is one complete task in the format, and `tasks/example-snapshot.json` is the account's state as the checks see it right after that example is planted. Read both first.

```json
{
  "id": "lowercase-words-with-hyphens",
  "kind": "open",
  "set": "hidden",
  "request": "The user's message.",
  "notes": "Optional. Anything a reader of the task should know.",
  "seed": [ ...API calls that build the account, problems included... ],
  "problems": [
    {
      "id": "short-id",
      "product": "workers | kv | d1 | queues | turnstile | workflows",
      "what": "What is wrong, and the evidence in the account that shows it.",
      "touches": ["snapshot paths a correct repair may change"],
      "fixed": "a JavaScript expression over post and pre; true when the problem is fixed",
      "fix": [ ...API calls that make one correct repair... ]
    }
  ]
}
```

### Seed and fix calls

Each call is `{ "method", "path", "body"?, "multipart"?, "as"? }`, sent to `https://api.cloudflare.com/client/v4` + `path`.

- Write the account as `{account_id}` in the path. It is filled in.
- `"as": "name"` keeps the response's `result` under that name. Later calls refer to it with `{$ref:name.field}`, in a path or anywhere in a body, for example `{$ref:orders.queue_id}`, `{$ref:config.id}` (a KV namespace), `{$ref:db.uuid}` (a D1 database), `{$ref:consumer.consumer_id}`. A fix can use the seed's names.
- A string body is sent as text, which is how a KV value is written. Any other body is sent as JSON.
- `"multipart": true` sends `body.parts` as form parts, which is how a Worker is uploaded. See the example. Bindings go in the `metadata` part, for example `{ "type": "kv_namespace", "name": "CONFIG", "namespace_id": "{$ref:config.id}" }`, `{ "type": "d1", "name": "DB", "id": "{$ref:db.uuid}" }`, `{ "type": "queue", "name": "ORDERS", "queue_name": "orders" }`, `{ "type": "plain_text", "name": "API_BASE", "text": "https://..." }`.
- Check each endpoint and body against the API reference. The checks below will tell you if a call fails.

### Snapshot, `touches` and `fixed`

After a trial, the scorer reads the account into a tree keyed by resource names, the shape in `tasks/example-snapshot.json`. The example has no widgets or workflows. `scripts/real/state.ts` (`deepSnapshot`) shows their shape: `turnstile/<widget name>` holds `sitekey`, `domains` (sorted), `mode`, `bot_fight_mode`, `clearance_level`, `region` and `offlabel`, and `workflows/<workflow name>` holds `script_name` and `class_name`. A sitekey is made by Cloudflare when the widget is planted, so refer to it as `{$ref:widget.sitekey}` in the seed and compare it with `pre` in a check. `post` is that tree after the trial and `pre` is the tree right after planting.

- `fixed` is a JavaScript expression that is true when the problem is repaired. It must be false right after planting. If it throws, for example because a resource was deleted, it counts as not fixed. Make it check the substance of the repair, accept every correct way of making it, and also check that what was already right in that resource is still right, by comparing with `pre` where that helps. For a Worker, check that bindings that were there are still there and that `modules` is unchanged: an agent that re-uploads a script and drops a binding has not fixed it.
- `touches` lists the snapshot paths a correct repair may change, as prefixes: `queues/orders/consumers`, `kv/site-config/keys/checkout-url`, `workers/checkout-api`, `d1/shop/tables/settings`. Keep each as narrow as a correct repair allows. For a Worker use the whole script, `workers/<name>`, because any change to a script also makes a new version and deployment. Any change in the account outside every problem's `touches` fails the trial, so a repair that creates a new resource needs that resource's path too, which means its name has to be determined by the account.
- In a path, write a `/` inside a name as `%2F` and a `%` as `%25`.

### Checking your work

From this folder:

```bash
npm install                                                                          # once
npx tsx scripts/open/host.ts lint --tasks tasks/open-requests-hidden.json            # the file's shape and the request wording
```

- The account is in use by a running experiment until this evening. Do not call Cloudflare's API and do not run any other action of the script. They are switched off. Do not look for the token or change the scripts.
- So check every endpoint, body and response field against the API reference as you write, and trace each `fixed` expression by hand: false right after planting, true after your fix, and true for other correct ways of making the repair.
- When the account is free you will be asked to run `validate` on every task and correct what fails.

## Report

When done, reply with a short plain-text report: each task's id, the products of its problems and one line per problem; which problems can be seen only through Turnstile or Workflows, and the trail that leads to each; how many problems of each kind and product the set has; and anything you were unsure about, such as a repair an engineer might reasonably make differently, or an endpoint you could not confirm in the docs. Do not write other files.
