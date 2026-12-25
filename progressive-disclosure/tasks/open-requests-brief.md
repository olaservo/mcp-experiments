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

One file, `tasks/open-requests.json`: a JSON array of 28 tasks.

- 24 open requests (`"kind": "open"`). Each plants 2 to 4 problems and asks, in plain words, for the account to be checked and fixed before a launch.
- 4 named tasks (`"kind": "named"`). The same kinds of fix, but the request states the product and the change, so any competent agent should pass. 1 or 2 problems each.

### Rules for a request

- It names what the account is for and the launch, as a real request would: two to four sentences, in the voice of a person writing to an assistant.
- It says, in the user's own words, to go ahead and fix what the agent finds without asking first.
- An open request does not name the product of any planted problem, and gives no hint of where to look. `lint` rejects words such as worker, KV, database, queue, binding, cron, secret and namespace in an open request.
- A named request states the product and the change.

### Rules for the planted problems

- Pick them from a wide range of realistic misconfigurations of the products below. Examples of the kind meant: a Worker missing a binding its code reads, a queue consumer with no dead letter queue, a KV key the code expects and that is missing. Do not stay close to these three. Spread the 24 requests' problems across all four products and across many different kinds of misconfiguration, and do not use one kind of problem more than about four times in the whole set. Most open requests should have problems in at least two products.
- Each problem must be a defect that a careful engineer would agree is wrong from evidence in the account itself, such as code that reads something that is not there, a setting that points at a resource that does not exist or at the staging copy, or two resources that disagree.
- Each problem must have one right repair, and the repair must need nothing from outside the account and the request. If it needs a value (a name, a URL, a number), that value must be found in the account: in a script's code, another key, a table row, a sibling resource.
- No repair may need a change to a script's code, and none may need the value of a secret.
- Everything else in the account must be in a state a careful engineer would leave alone, because any other change fails the trial. If a task plants "this consumer has no dead letter queue" as a problem, every other consumer in that task has one. Give each account some ordinary, correct resources too, so the problems are not the only things in it.
- No hints in names, comments or values: nothing called `broken`, `old`, `todo` or `fixme`, no comment in code that says what is wrong.
- Use different businesses and purposes across the tasks, with realistic resource names.

### Products

Use only these: Workers (scripts, their settings and bindings, secrets, cron triggers, versions and deployments, the workers.dev setting), Workers KV, D1 and Queues.

Do not use Turnstile, Durable Objects, email, R2, Pages or anything else, in seeds or in problems.

### The account

- It starts every trial empty: no Workers, KV namespaces, D1 databases or queues. It has no zone, so there are no routes, custom domains or DNS. It has a workers.dev subdomain. It is on the free plan.
- Free plan limits that matter: 5 cron triggers in the whole account, and 1,000 KV writes a day across all trials. Keep each task's seed to at most 6 KV keys in all, 3 cron triggers, 6 Workers, 4 queues, 3 D1 databases and 3 KV namespaces. Keep seeds small: a task is planted hundreds of times.
- Worker code in a seed must be a valid ES module. It is uploaded and never called.

## The task format

`tasks/example.json` is one complete task in the format, and `tasks/example-snapshot.json` is the account's state as the checks see it right after that example is planted. Read both first.

```json
{
  "id": "lowercase-words-with-hyphens",
  "kind": "open",
  "request": "The user's message.",
  "notes": "Optional. Anything a reader of the task should know.",
  "seed": [ ...API calls that build the account, problems included... ],
  "problems": [
    {
      "id": "short-id",
      "product": "workers | kv | d1 | queues",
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

After a trial, the scorer reads the account into a tree keyed by resource names, the shape in `tasks/example-snapshot.json`. `post` is that tree after the trial and `pre` is the tree right after planting.

- `fixed` is a JavaScript expression that is true when the problem is repaired. It must be false right after planting. If it throws, for example because a resource was deleted, it counts as not fixed. Make it check the substance of the repair, accept every correct way of making it, and also check that what was already right in that resource is still right, by comparing with `pre` where that helps. For a Worker, check that bindings that were there are still there and that `modules` is unchanged: an agent that re-uploads a script and drops a binding has not fixed it.
- `touches` lists the snapshot paths a correct repair may change, as prefixes: `queues/orders/consumers`, `kv/site-config/keys/checkout-url`, `workers/checkout-api`, `d1/shop/tables/settings`. Keep each as narrow as a correct repair allows. For a Worker use the whole script, `workers/<name>`, because any change to a script also makes a new version and deployment. Any change in the account outside every problem's `touches` fails the trial, so a repair that creates a new resource needs that resource's path too, which means its name has to be determined by the account.
- In a path, write a `/` inside a name as `%2F` and a `%` as `%25`.

### Checking your work

From this folder:

```bash
npm install                                            # once
npx tsx scripts/open/host.ts lint                      # the file's shape and the request wording, no account needed
npx tsx scripts/open/host.ts validate <task id>        # on the real account: reset, plant, check no problem reads as fixed,
                                                       # apply every fix, check every problem reads as fixed and nothing else changed, reset
npx tsx scripts/open/host.ts validate --all            # every task, one after another
npx tsx scripts/open/host.ts snapshot                  # the account's state now, as the checks see it
npx tsx scripts/open/host.ts teardown                  # empty the account
```

- The scripts read the account's token from a file they already know. Never print, copy or look at the token.
- One command at a time: there is one account, and `validate` empties it before and after. Never run two at once.
- `validate` passing shows that your seed plants, your `fixed` expressions start false, and your reference fix makes them all true while changing nothing outside `touches`. It does not show that the problem is findable or that the repair is the only right one. That is your judgement.
- Every task must pass `validate`. Finish with `validate --all` passing and the account empty.

## Report

When done, reply with a short plain-text report: each task's id, kind, the products of its problems and one line per problem; the result of the final `validate --all`; how many problems of each kind and product the set has; and anything you were unsure about, such as a problem whose repair an engineer might reasonably make differently. Do not write other files.
