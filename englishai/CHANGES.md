# englishai 7

## New rules (rules.txt)
- **Friends:** goes both ways.
- **Marriage:** husband, wife, spouse, "marries". Goes both ways. No rule limits anyone to one spouse.
- **Grandparents and grandchildren:** worked out from father and mother.
- **Uncles, aunts, nephews, nieces, cousins:** worked out from brothers, sisters and children.
- **Opposites:** happy/sad, awake/asleep, rich/poor, tall/short, young/old, sick/healthy, strong/weak, angry/calm. "not happy" does not mean "sad".
- **Dead people** are not awake.
- **Meeting** goes both ways.
- **No circles:** two people cannot be each other's parent.
- **hope** and **fear** are attitudes like think: held by someone, not necessarily true.

## Bigger library
- New family words, plus "grandpa", "granny", "auntie", "hubby", "bestie" and others.
- New verbs: like, marry, meet, hit, hope, fear.
- 30 built-in names, and "add name zara" in chat (`add_name("zara")` in code). Added names are forgotten when Python restarts.
- New names have no built-in sex, and are not assumed to be different people from each other.

## Change to the engine
infer.py now skips a rule when nobody in memory has the fact it tests. This is for speed only: without it the tests took about three times as long. Delete the two-line `if` in `_propagate` to turn it off.

## Limits
- Family rules work forwards only: "john is mary's grandfather" does not invent the parent in between.
- Half-siblings and in-laws are not covered.
- "was married by" is not read, since it can mean who performed the wedding.
