We're putting a gate in front of our metrics store, and Prometheus will post to it with remote write 1.0. Write its reader in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn kept_series(body: [u8], drop: str) -> Option<Vec<str>>`

`pub fn ended_series(body: [u8]) -> Option<Vec<str>>`

`body` is the request body as it arrives, still compressed. Inside is this message, sometimes with fields we don't list:

```
message WriteRequest { repeated TimeSeries timeseries = 1; }
message TimeSeries { repeated Label labels = 1; repeated Sample samples = 2; }
message Label { string name = 1; string value = 2; }
message Sample { double value = 1; int64 timestamp = 2; }
```

`drop` is a regular expression for metric names, with the rules of Prometheus relabelling: RE2 syntax, and it must match the whole name. Ours lists hundreds of names. `kept_series` returns the series that it doesn't match. `ended_series` returns those whose last sample is the staleness marker, the NaN with the bits `0x7ff0000000000002`.

Keep the order of the body, and write a series as Prometheus prints it, with labels as sent, empty ones too: `http_requests_total{code="200",path="/a"}`, or just the name if there are no others. Escape backslashes, quotes and newlines in label values.

Return `.None` if the body is damaged or the expression is broken.
