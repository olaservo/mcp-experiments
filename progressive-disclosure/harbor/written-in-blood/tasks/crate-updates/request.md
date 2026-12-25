We want a small bot that tells us which versions our Rust project could move to without touching its manifest. Write the part that decides, in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn newest(manifest: str, released: Vec<str>) -> Vec<str>`

`manifest` is the text of a Cargo manifest. `released` has one entry per published release, such as `serde 1.0.210`, in no particular order. For every entry under `[dependencies]`, in the order of the file, return the highest release that Cargo would accept for its version requirement, such as `serde 1.0.210`, or `serde none` when nothing fits. A dependency can be written in any form Cargo allows, including its own `[dependencies.serde]` table. Leave out dependencies without a version, such as those that only have a path, and leave out dev and build dependencies. If the manifest cannot be read, return an empty list.
