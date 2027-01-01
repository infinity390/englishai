# Phrasings for review

## Skipped: the sentence does not say enough to build a tree

| Phrasing | Why | Possible reading |
|---|---|---|
| "bob is thought to be dead" | No thinker is named. "bob is thought **by john** to be dead" works. | think(someone, die(bob)) needs an unnamed holder |
| "mary was killed", "was mary killed" | No killer is named. | die(mary) for the statement; the question must not become "is mary dead" |
| "according to john, ..." | Could mean he says it or thinks it. "in john's opinion" works (think). | say or think |
| "john told mary that ...", "john says to mary ..." | The parser builds `convey`, which the engine does not store. | say, dropping the listener |
| "john suspects / hopes / feels / doubts that ..." | Weaker than, or different from, think and want. | |
| "might", "maybe", "probably", "will" | Hedges and future tense have no tree. | |
| "john is a liar" | A habit, not one judgement. | lying(john) |
| "john and mary are alice's parents" | Two facts in one sentence; one sentence gives one tree. | two statements |
| "alice has a sister" (no name), "does alice have a brother" | Needs an unnamed person. | |
| "who are alice's siblings / parents" | Needs two queries joined. | |
| "who is right", "who is telling the truth" | The engine only lists people who are mistaken or lying. | |
| "john and alice are brothers / brother and sister" | Says something about both people's sex at once. | |
| "X is Y's friend / buddy / pal" | The rules have no friend relation. | |
| "mary is no longer my sister" | A change over time. | |
| "mary is dead, right?" (tag questions) | Punctuation is dropped, so it looks like a statement. | |

## Skipped: the engine cannot store it

- "john does not think / say that ..." is rejected: negated attitudes are not supported.
- "john is lying" as a **statement** is rejected: lying is worked out, never told.

## Accepted, but check that you agree

- "isn't mary dead?" is read like the old "is mary not dead": it answers "no" if she is dead. Many English speakers would say "yes".
- "john's killed mary" reads as "john killed mary". "mary's killed" (without "by") reads as "mary killed", not "mary is killed".
- "is sure / certain / convinced that" and "reckons / supposes / assumes" all mean think.
- "claims / states / insists / declares" all mean say; "realizes" and "is aware" mean know.
- "not really dead" means "not dead".
- Past and present are not told apart, as before ("did", "was" and "has" are read like the present).
- "parent", "child" and "sibling" become father/mother, son/daughter or brother/sister, so someone's sex must be known (a sibling needs only one of the two). john, bob, mary and alice come from rules.txt; for others say "lucy is a girl" first.
- "what does john think about mary" lists what he thinks and keeps the lines that mention "mary" by name. A fact worded only as "my mother" is left out.
