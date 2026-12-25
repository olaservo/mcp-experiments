Our moderators keep their filter rules in a file called `rules.yml`, and the chat server has to say which rules a message hits. Write that check in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn rules_hit(file: str, message: str) -> Option<Vec<str>>`

`file` is the text of `rules.yml`. It has a top-level list called `rules`. Each rule has a `name`, a `pattern` and sometimes `enabled: false`, which switches it off. Return the names of the enabled rules that match, in file order. A pattern is a regular expression in RE2 syntax and may match anywhere in the message.

The moderators use every way of quoting the format allows, and they share patterns with anchors and aliases. Messages can be 50,000 characters long and people do try to choke the filter, so no pattern may be slow or give up. If the file or any pattern in it is broken, return `.None`.
