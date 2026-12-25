Our bot raises the pins in Python projects, and a person approves each change as a patch. Write its core in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn pin_patch(pipfile: str, pins: Vec<(str, str)>) -> Option<str>`

`pub fn apply_patch(pipfile: str, patch: str) -> Option<str>`

`pipfile` is the text of a project's Pipfile. Each item of `pins` is a package's name, as the file spells it, and its new version specifier, such as `==2.32.0`. Look in `[packages]` first and then in `[dev-packages]`. An entry is a string, or a table with a `version`. Write new pins in double quotes and change nothing else: comments, spacing and line endings stay, and so does an entry that already has the new version, whatever its quotes. Return the change as a unified patch from `a/Pipfile` to `b/Pipfile` with three lines of context, and no dates in its two header lines. If nothing changes, return an empty text. Return `.None` if the file is broken, or if any of the packages isn't listed or has no version.

`apply_patch` returns the file with the approved `patch` in it. The file may have moved on since, so return `.None` unless the patch fits line for line, at the line numbers it gives. Return `.None` too if the result is no longer a valid Pipfile. An empty patch changes nothing.
