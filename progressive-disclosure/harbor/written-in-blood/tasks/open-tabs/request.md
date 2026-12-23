Our bar's till writes a line whenever a tab is opened or closed, and at closing time the staff want the list of tabs that are still open. Write that in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn still_open(events: Vec<str>) -> Vec<str>`

Each event is `open NAME` or `close NAME`, in the order it happened. A name can contain spaces, such as `open Table 12`. Return the names of the tabs that are still open, in the order they were opened, the oldest first, because the staff call them in that order.

Opening a tab that is already open changes nothing. Closing one that is not open is ignored. A tab that was closed and opened again counts from the last time it was opened. A busy weekend has tens of thousands of events.
