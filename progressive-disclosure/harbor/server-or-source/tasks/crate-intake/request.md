Our private crate registry takes uploads as `.txz` tarballs. Authors make them with GNU tools, bsdtar or Python, so expect every common flavour of tarball, long paths included. Write the intake check in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn crate_files(upload: [u8]) -> Option<Vec<str>>`

`pub fn crate_deps(upload: [u8]) -> Option<Vec<str>>`

`upload` holds the bytes of the tarball as we received it. `crate_files` returns each regular file as `path size`, in archive order, with its full path in the tarball and its size in bytes. `crate_deps` returns the crates under `[dependencies]` in the Cargo manifest, in the order written, without the optional ones. If an entry is renamed with `package`, give the real crate name.

Everything must sit in one folder called `name-version`, using the name and version from the manifest. The crate's own manifest is directly inside that folder, and there may be others further down.

Both functions return `.None` for an upload we have to turn away:

- it is damaged, or the tarball stops before its proper end
- it unpacks to more than 1 MiB
- a path is absolute or contains `..`
- the same file is in it twice
- the manifest is missing or broken, or a file is outside the folder
