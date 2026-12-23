We mirror a Certificate Transparency log (RFC 6962, SHA-256) and must not believe an entry is in it until we have checked the audit path ourselves. Write that check in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn is_logged(entry: Vec<u8>, index: u64, tree_size: u64, path: Vec<str>, root: str) -> bool`

`entry` is the leaf input as raw bytes, `index` its zero-based position, and `tree_size` and `root` come from a tree head we already trust. `path` is the audit path in the order the log returns it, from the leaf's sibling up. Hashes are 64 hex digits.

Return true only if the path proves that exactly this entry is at exactly this index in that tree. Be strict: a path that is too long or too short, an index outside the tree, or a hash that is not valid hex means false, never a crash.
