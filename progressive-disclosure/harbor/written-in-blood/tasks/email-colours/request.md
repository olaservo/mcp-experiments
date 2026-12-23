Our design team writes colours the modern CSS way, and many email clients only understand hex. Write the converter for our email builder in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn to_hex(css: str) -> Option<str>`

It takes one CSS colour and returns it as lowercase `#rrggbb`, or `#rrggbbaa` when the colour is not fully opaque. It has to accept:

- hex with 3, 4, 6 or 8 digits
- `rgb()` and `rgba()`, with commas or spaces, numbers or percentages, and an optional alpha
- `oklch()` with an optional alpha
- the named CSS colours, such as `rebeccapurple`

Names and functions work in any mix of upper and lower case, as in CSS, and white space around the value is ignored. Channels outside their range are clamped. Anything else, such as `#12345` or `blurple`, gives `.None`.
