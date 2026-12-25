Our phone notifications have a limit in bytes, and long chat messages have to be shortened before we send them. Write that in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn preview(message: str, max_bytes: u64) -> str`

If the message fits in `max_bytes` bytes of UTF-8, return it unchanged. Otherwise return as much of its beginning as possible followed by `…`, the single ellipsis character, so that the whole result is at most `max_bytes` bytes. Never cut a character in half: our users write in every language and use a lot of emoji. Splitting an emoji that is made of several code points is fine. `max_bytes` is always at least 3, which is the size of the ellipsis.
