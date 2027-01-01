"""Brackets, counting, new words, the step-by-step builder and rule checking."""
from .chat import ChatBot

OK = "okay."
RULE = "if someone is rich and (tall or strong) then they are happy"
CASES = [
    [(RULE, OK), ("john is rich", OK), ("is john happy", "i do not know."),
     ("john is strong", OK), ("is john happy", "yes."), ("why", "has: (tall or strong)")],
    [("if someone is at least 2 of (rich, tall, kind) then they are lucky", OK),
     ("tom is rich", OK), ("is tom lucky", "i do not know."), ("tom is kind", OK),
     ("is tom lucky", "yes.")],
    [("if someone has at least two friends then they are popular", OK),
     ("mary is john's friend", OK), ("is john popular", "i do not know."),
     ("bob is john's friend", OK), ("is john popular", "yes.")],
    [("define successful as rich and (famous or popular)", OK), ("john is rich", OK),
     ("is john successful", "i do not know."), ("john is famous", OK),
     ("is john successful", "yes."), ("check rule 1 for john", "has: holds   john is famous"),
     ("delete rule 1", "has: forgotten"), ("rules", "has: not taught")],
    # a line with a choice, then another line: the second applies to both choices
    [("new rule", "has: one condition per line"), ("is tall or strong", "has: added"),
     ("and is not sad", "has: x is tall and x is not sad"), ("is john tall?", "has: still building"),
     ("then they are happy", "has: save it"), ("yes", OK),
     ("john is tall", OK), ("is john happy", "i do not know."),
     ("john is not sad", OK), ("is john happy", "yes.")],
    [("new rule", "has: one condition"), ("blah blah", "has: could not add"),
     ("then they are happy", "has: at least one condition"), ("cancel", "has: dropped"),
     ("rules", "has: not taught")],
    # a choice inside brackets must not repeat the other ways
    [("if someone is (rich or tall) or has two sons then they are lucky", OK),
     ("check rule 1 for tom", "has: way 3"), ("tom is tall", OK), ("is tom lucky", "yes.")],
    # the father and mother of one child count as husband and wife
    [("john is tom's father", OK), ("mary is tom's mother", OK), ("is john mary's husband", "yes."),
     ("are john and mary married", "yes."), ("who is john's wife", "john's wife is mary")],
    [("define rich as tall", "has: already means"),
     ("define heroic as heroic and tall", "has: cannot be defined by itself"),
     ("if someone has at most two friends then they are sad", "has: at least"),
     ("if someone is (rich or tall then they are sad", "has: brackets"),
     ("if someone is at least 3 of (rich, tall) then they are sad", "has: cannot take")],
]


def run():
    failures, total = [], 0
    for case in CASES:
        bot = ChatBot()
        for said, want in case:
            total += 1
            got = bot.reply(said)
            ok = want[5:] in got if want.startswith("has: ") else got == want
            if said == "check rule 1 for tom":
                ok = ok and "way 4" not in got
            if not ok:
                failures.append(f"{said!r}: expected {want!r}, got {got!r}")
    print(f"builder checks: {total - len(failures)} of {total} passed")
    for f in failures:
        print(" ", f)
    return not failures
