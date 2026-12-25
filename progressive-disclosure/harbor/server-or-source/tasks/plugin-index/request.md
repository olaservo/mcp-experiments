Our editor installs plugins from an index file, `plugins.yml`. Write its version chooser in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn pick_version(index: str, plugin: str, wanted: str, editor: str) -> Option<str>`

`pub fn updates(index: str, installed: Vec<(str, str)>, editor: str) -> Option<Vec<str>>`

`index` is the text of `plugins.yml`:

```
plugins:
  spell-check:
    - version: 1.10.0
      editor: ">=2.4, <4"
    - {version: 1.9.0, yanked: true}
```

Releases are in no particular order. `editor` in a release says which editors it runs on; without it, all of them. Authors use anchors and aliases. `wanted` is a requirement like those in the index. Requirements and versions follow Cargo's rules, pre-releases included. The parameter `editor` is the running version.

`pick_version` returns the newest release that fits both `wanted` and the editor and isn't yanked, or an empty text if there is none or the plugin isn't listed.

`installed` has pairs of plugin name and installed version. `updates` returns `name old -> new` for each one with a newer release that Cargo would call compatible, under the same conditions, in order.

Return `.None` if a version or requirement you were given is malformed, or if the index is broken: bad syntax, a plugin or field that is there twice, or a bad version or requirement in a plugin you look up.
