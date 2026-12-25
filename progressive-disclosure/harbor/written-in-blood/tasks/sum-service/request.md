We are adding a small calculator service that other programs call over JSON-RPC 2.0. Another team does the sockets. Write the part that takes one incoming message and works out the reply, in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn reply_to(message: str) -> Option<str>`

It knows two methods, both on whole numbers:

- `subtract` takes `[42, 23]`, or the same by name, `{"minuend": 42, "subtrahend": 23}`, and gives 19.
- `sum` takes a list of any length and gives the total.

Return the reply as JSON text, or `.None` when the specification says nothing is sent back. Follow the specification for everything else: batches, notifications, ids, and its standard error codes for broken JSON, bad requests, unknown methods and wrong parameters. The wording of error messages is up to you.
