Our CDN has served a stale or mangled logo more than once. We want a check that compares what it serves with the export that design approved. Write its core in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn logo_drift(served: [u8], approved: [u8]) -> Option<u64>`

`pub fn logo_size(served: [u8]) -> Option<(u64, u64)>`

`served` is the body of the CDN's response as it came over the wire, with `Content-Encoding: br`. Inside is the logo as a vector file (SVGs only). `approved` holds the bytes of the approved PNG.

`logo_drift` draws the served logo at the width and height of the PNG and returns how many pixels differ. A pixel differs if its red, green, blue or alpha is more than 2 levels away, from 0 to 255 and with colours not premultiplied. Two fully transparent pixels are always the same, whatever colour is stored in them.

`logo_size` returns the width and height in pixels at which the logo draws when nobody gives it a size.

Both return `.None` if the body is damaged, or if what is in it draws nothing at all. That happens: we have been served an HTML error page with status 200. `logo_drift` also returns `.None` if the PNG is damaged.
