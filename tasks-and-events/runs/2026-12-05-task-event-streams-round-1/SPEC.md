# Wire shapes for the task event streams experiment

Built against Luca's Task Event Streams draft at `f45b085` (ext-events#2, `proposals/XXXX-task-event-sources.md`), plus two experimental shapes that the draft does not have yet. Server and client both build to this file.

## 1. `eventStream` on `Task` (from f45b085)

```json
"eventStream": { "name": "job.log_lines", "arguments": { "job_id": "...", "namespace": "..." }, "initialCursor": "0" }
```

- Server: sends it on `CreateTaskResult` and on every non-terminal `tasks/get` result, only when the request declared both the tasks and the events extensions. Same `name`, `arguments` and `initialCursor` every time. Never on a terminal result.
- The field was `eventSource` with `input` at 0e4939d. Neither side keeps the old name.
- Client: subscribes from `CreateTaskResult`. When a `tasks/get` result carries `eventStream` and the client has no subscription for that task and stream, it subscribes, with its own last cursor if it has one, otherwise with `initialCursor`. This is the restart-recovery path.

## 2. Experimental: several streams per task (`eventStreams`)

Peter's review comment (r4803423115) and Luca's reply (r4803453440): offer the model several streams with descriptions and let it subscribe to the ones it wants.

```json
"eventStreams": [
  { "name": "job.log_lines", "arguments": {...}, "initialCursor": "0" },
  { "name": "job.metrics",   "arguments": {...}, "initialCursor": "0" }
]
```

- Sent instead of `eventStream`, under the same rules as section 1.
- Descriptions come from `events/list`. Each entry adds no description field.

## 3. New event type `job.metrics`

- Same arguments, cursor and payload shape as `job.log_lines` (`{ lines: string[], stage: string }`), and the cursor is still the count of log lines read.
- It delivers only the log lines that report an evaluation metric: lines matching `/\beval_\w+\b/`. The cursor still advances past the lines it skips. A poll that skipped lines and found no match returns no events and the advanced cursor.
- It stands in for a server that knows which of its job's output is a result, such as tracked metrics.
- `events/list` descriptions, written so the model can choose:
  - `job.log_lines`: "Every new log line from a Hugging Face Job, in batches, including setup output and progress lines. The cursor is the number of lines already read, so \"0\" replays the log from its first line."
  - `job.metrics`: "Only the log lines from a Hugging Face Job that report an evaluation metric (for example eval_loss), usually one per epoch. Other lines are skipped. The cursor is the number of log lines already read, so \"0\" replays from the first line."

## 4. Experimental: normal end (ext-events#26, change 3)

- Server: an `events/poll` result for `job.log_lines` or `job.metrics` carries `"terminated": true` once the job is in a terminal stage and every line has been delivered. No `error`.
- Client: on `terminated: true` it delivers that poll's events, then removes the subscription without resubscribing and without reporting a failure. It keeps polling `tasks/get` as the draft requires.

## 5. Server modes

`MCP_TASK_EVENT_STREAM`, replacing `MCP_TASK_EVENT_SOURCE`:

| Value | Task carries |
|---|---|
| unset | nothing |
| `log_lines` | `eventStream` for `job.log_lines` |
| `metrics` | `eventStream` for `job.metrics` |
| `choice` | `eventStreams` with both |

## 6. Client modes

`mcp.servers.<name>.task_event_streams` (or the existing experimental setting, renamed):

- `auto`: subscribe to `eventStream`, or to every entry of `eventStreams`.
- `choice`: do not subscribe. Tell the model, in the text that reports the new task, which streams the task offers, with each one's `events/list` description, and that it can subscribe with the `tasks` tool. Add a `tasks` action `subscribe` that takes the task handle and a stream name. Once subscribed, a stream behaves as in `auto` for waking the model and ending `tasks wait`.

The wait rule is the one from #1141 at `02cb42e9d`: `tasks wait` returns on any background update.
