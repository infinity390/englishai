"""Explanations, conflicts, taught rules, suppositions and chat manners."""
from .chat import ChatBot

CASES = [
    # the explanation leaves out what is not needed
    [("john is bob's father", "okay."), ("mary is tall", "okay."),
     ("bob is alice's father", "okay."), ("is john alice's grandfather", "yes."),
     ("why", "yes, because you told me: john is bob's father; bob is alice's father.")],
    [("why", "has: first")],
    [("is mary a girl", "yes."), ("how do you know", "has: without being told")],
    [("mary is dead", "okay."), ("tom is rich", "okay."),
     ("mary is alive", "has: clashes with what you said: mary is dead.")],
    # taught rules, forwards and backwards
    [("if someone is rich then they are happy", "okay."), ("john is rich", "okay."),
     ("is john happy", "yes."), ("why", "has: if someone is rich")],
    [("if someone is rich, they are happy", "okay."), ("bob is not happy", "okay."),
     ("is bob rich", "no.")],
    [("every dog is happy", "okay."), ("sam is a dog", "okay."), ("is sam happy", "yes.")],
    [("john is rich", "okay."), ("john is sad", "okay."),
     ("if someone is rich then they are happy", "has: cannot accept")],
    [("if someone is rich then they are happy", "okay."), ("undo", "has: forgotten"),
     ("john is rich", "okay."), ("is john happy", "i do not know.")],
    [("if john is rich then mary is happy", "okay."), ("john is rich", "okay."),
     ("is mary happy", "yes.")],
    # supposing stores nothing
    [("john is bob's father", "okay."), ("what if bob is alice's father", "has: grandfather"),
     ("is john alice's grandfather", "i do not know.")],
    # a new name is only learnt with permission
    [("zorvan is rich", "has: is it a person"), ("yes", "okay."), ("is zorvan rich", "yes.")],
    [("i want to die", "has: 14416"), ("memory", "has: not told me anything")],
]


CASES += [
    # "or", "and", "not" in one condition
    [("if someone is rich or tall and not sad then they are happy", "okay."),
     ("john is rich", "okay."), ("bob is tall", "okay."), ("bob is not sad", "okay."),
     ("is john happy", "yes."), ("is bob happy", "yes.")],
    [("if someone is rich and not sad then they are happy", "okay."), ("john is rich", "okay."),
     ("is john happy", "i do not know."), ("john is not sad", "okay."),
     ("is john happy", "yes.")],
    # two people
    [("if someone is someone else's friend and they are rich then the other is lucky",
      "okay."),
     ("if someone is someone else's friend and someone else is rich then they are lucky", "okay."),
     ("john is bob's friend", "okay."), ("bob is rich", "okay."), ("is john lucky", "yes.")],
    [("if x is y's friend and y is rich then x is lucky", "okay."), ("tom is rich", "okay."),
     ("sam is tom's friend", "okay."), ("is sam lucky", "yes.")],
    [("anyone who has a rich friend is happy", "okay."), ("mary is john's friend", "okay."),
     ("mary is rich", "okay."), ("is john happy", "yes.")],
    # negated relations satisfy conditions
    [("if x does not like y and y is rich then x is sad", "okay."), ("bob is rich", "okay."),
     ("john does not like bob", "okay."), ("is john sad", "yes.")],
    # rules that cannot be used are refused, and change nothing
    [("if someone is rich then y is happy", "has: does not"),
     ("if someone is rich then their mother is happy", "has: cannot"),
     ("if someone is lying then they are sad", "has: cannot"),
     ("if someone is rich then they are happy or sad", "has: cannot"),
     ("if someone is rich unless they are sad then they are happy", "has: unless"),
     ("memory", "has: not told me anything")],
    [("if someone is rich then they are happy", "okay."),
     ("if john were rich, would he be happy?", "supposing that, yes."),
     ("is john rich", "i do not know."),
     ("what would make john happy", "it would follow if john is rich.")],
    # "he" and "she" across messages
    [("mary is tall", "okay."), ("is she tall", "yes.")],
    [("he is rich", "has: who")],
    [("mary is tall", "okay."), ("john is rich", "okay."), ("is she tall", "yes."),
     ("john, bob and tom are happy", "okay."), ("is he rich", "has: who")],
    [("every is rich", "has: do not understand")],
    [("lucy, emma and anna are my sisters", "okay."), ("is anna my sister", "yes."),
     ("why", "has: lucy, emma and anna"),
     ("forget that lucy, emma and anna are my sisters", "has: forgotten")],
]

CASES += [
    [("if john thinks that mary is dead then john is sad", "okay."),
     ("john thinks that mary is dead", "okay."), ("is john sad", "yes.")],
    [("if bob were a dog would he be an animal?", "supposing that, yes.")],
    [("if someone likes someone else and they like them then they are happy", "has: use x and y"),
     ("if x likes y and y likes x then x is happy", "okay."), ("john likes mary", "okay."),
     ("is john happy", "i do not know."), ("mary likes john", "okay."),
     ("is john happy", "yes."), ("is mary happy", "yes.")],
]

CASES += [
    [("if someone is rich, they are happy", "okay."),
     ("forget that if someone is rich, they are happy", "has: forgotten"),
     ("memory", "has: not told me anything")],
]

WIFE = [("i am bob", "okay."), ("lucy is my wife", "okay."), ("is lucy happy", "yes.")]
CASES += [[(rule, "okay.")] + WIFE for rule in (
    "every girl is happy if they have a husband",
    "every girl is happy if she has a husband",
    "every person is happy if they have a husband",
    "if a girl has a husband she is happy",
    "every girl who has a husband is happy",
    "if a girl has a husband the girl is happy",
    "if someone is a girl and has a husband then they are happy",
    "girls who have a husband are happy",
    "anyone who is a girl and has a husband is happy",
    "a girl is happy when she is married to someone",
)]
CASES += [
    # "somebody" as an object is another person, not the subject again
    [("if someone is a boy and has killed somebody then they are happy", "okay."),
     ("i am a boy", "okay."), ("am i happy", "i do not know."), ("i killed john", "okay."),
     ("am i happy", "yes.")],
    [("if someone has killed a rich boy then they are sad", "okay."), ("john is a boy", "okay."),
     ("mary killed john", "okay."), ("is mary sad", "i do not know."),
     ("john is rich", "okay."), ("is mary sad", "yes.")],
    [("if someone is a boy and they are a killer then they are happy", "okay."),
     ("bob killed john", "okay."), ("is bob a killer", "yes."), ("is bob happy", "yes."),
     ("who is a boy and has killed somebody", "bob.")],
    [("i am bob", "okay."), ("i killed my brother, bob", "has: cannot accept"),
     ("am i alive", "i do not know.")],
    [("i killed my brother", "okay."), ("who is dead", "has: your brother")],
    [("if someone has no husband then they are sad", "has: cannot"),
     ("if someone has not killed anyone then they are kind", "has: cannot"),
     ("forget", "has: forget what")],
    [("mary is dead", "okay."), ("forget that mary is not alive", "has: follows from: mary is dead")],
]

CASES += [
    [("when a boy likes a girl and she likes him, they are happy", "okay."),
     ("john likes mary", "okay."), ("is john happy", "i do not know."),
     ("mary likes john", "okay."), ("is john happy", "yes.")],
    [("if a person has a friend who is rich, that person is lucky", "okay."),
     ("people who are rich and healthy are happy", "okay."),
     ("if the girl is rich then she is proud", "okay."),
     ("if someone is a girl or a boy then they are a person", "okay."),
     ("mary is rich", "okay."), ("mary is healthy", "okay."),
     ("is mary happy", "yes."), ("is mary proud", "yes."), ("is mary a person", "yes.")],
]

CASES += [
    [("if someone has a wife and a son then they are proud", "okay."),
     ("mary is john's wife", "okay."), ("is john proud", "i do not know."),
     ("bob is john's son", "okay."), ("is john proud", "yes."),
     ("who is a killer", "nobody that i know of.")],
]

CHATTY = [("john is rich", "has: "), ("mary is tall", "has: "),
          ("forget that mary is tall", "forgotten: mary is tall"), ("is john rich", "yes.")]


# answer() takes rules too, not only the chatbot
WIFE_STORY = """i am john
your wife's name is mary
i killed your wife
i killed you
every boy who killed a boy is happy
{extra}
who is dead
who is happy"""


def run():
    from .ai import answer
    failures, total = [], 0
    for extra, want in (("", "mary, i\nnothing that i know of"),
                        ("you are a boy\n", "mary, i\nyou")):
        total += 1
        got = answer(WIFE_STORY.format(extra=extra))
        if got != want:
            failures.append(f"answer() with a rule: expected {want!r}, got {got!r}")
    for case in CASES + [CHATTY]:
        bot = ChatBot(chatty=case is CHATTY)
        for said, want in case:
            total += 1
            got = bot.reply(said)
            ok = want[5:] in got if want.startswith("has: ") else got == want
            if not ok:
                failures.append(f"{said!r}: expected {want!r}, got {got!r}")
    print(f"reasoning checks: {total - len(failures)} of {total} passed")
    for f in failures:
        print(" ", f)
    return not failures
