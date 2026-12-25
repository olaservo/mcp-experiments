Partners in our deals write their stake however they like: `1/3`, `0.125`, `2/7`. Before a deal closes we must know exactly how much is still unassigned, because a rounding slip has already cost us a day with lawyers. Write that check in Blood.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn unassigned(stakes: Vec<str>) -> Option<str>`

Each stake is written like `1`, `1/3` or `0.125`. Return one minus their sum, exact, as a fraction in lowest terms with the sign in front, such as `1/6`. Write a whole number without a denominator, so a fully assigned deal gives `0` and an empty list gives `1`. If more than everything was assigned, the answer is negative, such as `-1/12`. If any stake is not a number, or divides by zero, return `.None`. Deals can have dozens of partners with unrelated denominators.
