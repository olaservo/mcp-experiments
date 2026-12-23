Our Java service spreads customers over database shards with `Math.floorMod(key.hashCode(), shards)`. A new service, written in Blood, has to find the same shard for the same key, or it will look in the wrong database.

Give me one file, `app.blood`, in `namespace app`, with:

`pub fn shard_of(key: str, shards: i32) -> i32`

It must return exactly what the Java expression returns for a `String` key and an `int` number of shards, for every key: short and long ones, and ones with accents or emoji. As a reminder, `hashCode` starts at 0 and for each UTF-16 unit of the string multiplies by 31 and adds the unit, in 32-bit `int` arithmetic. `shards` is always at least 1.
