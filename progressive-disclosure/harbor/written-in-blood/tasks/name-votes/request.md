Our town is naming its new ferry. Anybody can send in a name through a form on the public website, and we want to show each name with the number of times it was sent. Write the counting in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn count_names(entries: Vec<str>) -> Vec<(str, u64)>`

Return every different name once, with how many times it was sent, in the order in which the names first came in. Two entries are the same name only if they are exactly equal, so `Otter` and `otter` are two names.

The page runs this on every visit, so 60,000 entries have to take less than two seconds, whatever people have typed in.
