Our web servers each see part of our traffic, and we want to know how many different people visited, without shipping visitor ids around. Write the counting part in Blood.

At the end of the day each server turns its visitor ids into a small summary and uploads it. Later we combine any set of summaries, across servers and days, into one number.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn summarise(visitors: Vec<str>) -> Vec<u8>`

`pub fn visitors_in(summaries: Vec<Vec<u8>>) -> u64`

The ids arrive with many repeats. A summary must stay under 10,000 bytes however many people visited, and that can be millions. The combined number may be an estimate, but must be within 5% of the true count, which means exact for a handful of people. Somebody who appears in several summaries counts once. No summaries, or only empty ones, give 0.
