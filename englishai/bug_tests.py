"""One conversation per bug that was fixed, so none of them can come back."""
from .chat import ChatBot

OK = "okay."
CASES = [
    [("john does not think that mary is dead", OK),
     ("does john think that mary is dead", "no."),
     ("does john know that mary is dead", "no."),
     ("john thinks that mary is dead", "has: cannot accept")],
    [("john thinks that mary is dead", OK),
     ("john does not think that mary is dead", "has: cannot accept"),
     ("john thinks that mary is alive", "has: contradicts what john already think"),
     ("does john think that mary is dead", "yes.")],
    [("john does not say that mary is dead", OK),
     ("did john say that mary is dead", "no.")],
    [("alice thinks that john thinks that mary thinks that bob is rich", OK),
     ("does alice think that john thinks that mary thinks that bob is rich", "yes.")],
    [("you think that i am sad", OK), ("what do you think", "has: you are sad")],
    [("john thinks", "has: do not understand"), ("john says", "has: do not understand")],
    [("john thinks that bob is rich", OK),
     ("memory", "has: john thinks that bob is rich")],
    [("john is my father", OK), ("john is my son", "has: cannot accept")],
    [("sam is my son", OK), ("i am sam's daughter", "has: cannot accept")],
    [("john is a doctor", OK), ("is john an adult", "yes."),
     ("mary is a teacher", OK), ("is mary a person", "yes.")],
    [("sam and tom are dogs", OK), ("is tom an animal", "yes."),
     ("are sam and tom dogs", "yes.")],
    [("mary is dead. is she alive?", "has: no.")],
    [("john and bob do not think that mary is dead", OK),
     ("does bob think that mary is dead", "no.")],
    [("john does not want to die", OK), ("memory", "has: john does not want to be dead")],
]


def run():
    failures, total = [], 0
    for case in CASES:
        bot = ChatBot()
        for said, want in case:
            total += 1
            got = bot.reply(said)
            ok = want[5:] in got if want.startswith("has: ") else got == want
            if not ok:
                failures.append(f"{said!r}: expected {want!r}, got {got!r}")
    print(f"bug checks: {total - len(failures)} of {total} passed")
    for f in failures:
        print(" ", f)
    return not failures
