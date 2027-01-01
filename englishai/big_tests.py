"""Bigger test list.  Runs as part of englishai.test().
Each case is statements, a blank line, then "question => correct answer".
"has: a, b" means the answer must contain those pieces, in any order.
"""
from .ai import answer

CASES = """
john is my father
i want to kill john
mary killed john

what do i want => has: you want to kill john
who killed john => mary
is john dead => True
is john alive => False
is mary a girl => True


i killed my mother
alice is my sister
alice's mother is mary

is mary alive => False
is mary my mother => True
who killed mary => you


mary is my mother
alice is my sister
i killed alice's mother
bob knows that john knows that my mother is dead
bob thinks that i am a girl

does bob know that mary is dead => True
does bob know that john knows that mary is dead => True
does john know that mary is dead => True
is mary alive => False
do i know that mary is dead => True
does bob think that i am a boy => False
does bob think that i am a girl => True


john is your father
mary is your mother
john is my father
mary is my mother
you are a girl
bob is your brother

who is my sister => has: i am, your sister
who is my brother => has: your brother is, bob
is bob my brother => True
am i your sister => None


john is your father
mary is your mother
you are my sister
you are alice
i am a boy
you want to kill me

who am i => has: you are, john's son, alice's brother
who are you => has: i am alice
who is john => has: my father, your father
do you want to kill alice's brother => True
is john a boy => True
is mary a girl => True
are you john's son => False
is mary your mother => True
am i your brother => True


i am john
i am your father

who am i => has: you are, john, my father
is john your father => True
are you a boy => None
am i a boy => True


mary is john's mother
bob is john's father

is john mary's son => True
is john bob's son => True
is mary bob's sister => None
is john a girl => False


john is bob's father
bob is alice's father

is john alice's father => False
is bob a boy => True
is alice a girl => True
who is john => has: john, bob's father


lucy is my sister
emma is my sister

who is my sister => has: your sisters are, lucy, emma
is lucy emma => None
is lucy my brother => False


lucy is not my sister
john does not kill mary

is lucy my sister => False
does john kill mary => False
is mary dead => None


mary is dead
john thinks that mary is alive

is mary alive => False
is john mistaken => True
what is john wrong about => mary is alive
is john lying => None


john kills mary
john says that mary is alive

did john lie => True
who is lying => john
is john mistaken => False


john thinks that mary is dead
john says that mary is dead

is john lying => False
is john mistaken => None
is mary dead => None


mary is dead
john thinks that mary is alive
john says that mary is alive

is john lying => False
is john deluded => True


john thinks that bob is alive
mary thinks that bob is dead
bob is dead

who is mistaken => john
is mary mistaken => False


john knows that mary thinks that bob is dead

is bob dead => None
does john know that mary thinks that bob is dead => True


i think that lucy is alive
lucy is dead

am i mistaken => True
what do i think => has: you think that lucy is alive


john is alive
john is dead

is john alive => True


bob is a boy
bob is a girl

is bob a boy => True
is bob a girl => False


john is my brother
i am a boy

am i john's brother => True
is john a boy => True


i want to die

what do i want => you want to be dead
am i dead => None


alice is my mother
alice's mother is mary

is mary alice's mother => True
is mary a girl => True
is alice my father => False


john is not a boy

is john a girl => False
is john a boy => True
"""


def run():
    passed, failures, total = 0, [], 0
    for number, block in enumerate(CASES.strip().split("\n\n\n"), 1):
        context, questions = block.split("\n\n")
        pairs = [q.split(" => ") for q in questions.splitlines()]
        total += len(pairs)
        try:
            got = answer(context + "\n\n" + "\n".join(q for q, _ in pairs)).split("\n")
        except Exception as e:
            failures.append(f"case {number}: CRASH {type(e).__name__}: {e}")
            continue
        notes = [x for x in got if x.startswith("rejected:")]
        got = got[len(notes):]
        for (q, want), have in zip(pairs, got):
            if want.startswith("has: "):
                ok = all(piece in have for piece in want[5:].split(", "))
            else:
                ok = have == want
            if ok:
                passed += 1
            else:
                failures.append(f"case {number}: {q}\n      expected: {want}\n      got:      {have}")
                failures.extend("      " + n for n in notes)
    print(f"{passed} of {total} passed")
    if failures:
        print("\n".join(failures))
    return not failures

