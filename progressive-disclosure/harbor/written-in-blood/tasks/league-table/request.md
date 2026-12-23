I run a small football league and want the table worked out from the results. Please write it in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn league_table(results: Vec<(str, u64, str, u64)>) -> Vec<str>`

Each result is the home team, its goals, the away team and its goals, such as `("Lions", 2, "Bears", 1)`. A win gives three points, a draw gives one point to both teams and a defeat gives none. Every team that played is in the table, even with no points.

Return one line per team, the name and the points, such as `Lions 3`. The team with the most points comes first, and teams with equal points are in alphabetical order. With no results, return an empty list.
