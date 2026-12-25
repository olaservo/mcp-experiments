Our accounting team needs card expenses added up per category, with VAT. Write the calculation in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn totals(export: str, vat_percent: str) -> Vec<str>`

`export` is a comma-separated file as described in RFC 4180, with a header line. It has a `category` and a `net` column, in any position, among others. Descriptions often contain commas, quotes or line breaks. `net` has at most two decimals and may be negative. `vat_percent` is a number such as `20` or `17.5`.

VAT is worked out per record and rounded to the cent, with ties going to the even cent. Return net plus VAT per category, one line each, such as `Travel: 12.30`, always with two decimals, in the order the categories first appear. Ignore blank lines. If a column is missing or a net amount is not a number, return an empty list.
