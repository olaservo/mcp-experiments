Our support staff paste a machine's address into the inventory page and want to see which teams are responsible for it. Write that lookup in Blood.

The inventory is a list of address blocks in CIDR notation, IPv4 and IPv6 mixed, each with a team. Blocks may contain one another. People often type a block with host bits left in, such as `10.1.2.3/8`, and mean the whole network, `10.0.0.0/8`.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn owners(blocks: Vec<str>, teams: Vec<str>, address: str) -> Vec<str>`

`teams[i]` belongs to `blocks[i]`. Return the team of every block that contains the address, the smallest block first. No block is listed twice. Skip any entry that is not a valid block, such as `10.0.0.0/33`. If the address itself is not valid, return an empty list. An IPv4 address is never inside an IPv6 block, or the other way round.
