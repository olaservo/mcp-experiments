Our wallet page asks an Ethereum node for token balances. The node answers with the raw amount as a hex quantity, such as `0x14d1120d7b160000`, and we have to show it in whole tokens. Write the formatting in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn display(raw: str, decimals: u64) -> Option<str>`

`raw` is `0x` followed by 1 to 64 hex digits in either case, so anything up to a full 256-bit number. `decimals` is how many places after the point the token has, from 0 to 77. Return the exact amount in ordinary digits, with no rounding, no exponent, no thousands separators and no trailing zeros after the point. Leave the point out for a whole number. With 18 decimals, the value above is `1.5`. Anything else in `raw`, such as a missing `0x`, gives `.None`.
