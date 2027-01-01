"""Checks the rule base.  Every rule must parse, and each family must work."""
from .ai import answer
from .infer import RULES, Condition, parse

CLASSES = {'mammal': ['dog', 'cat', 'cow', 'horse', 'lion', 'tiger', 'elephant', 'monkey', 'whale', 'rabbit', 'goat', 'sheep', 'deer', 'wolf', 'person'], 'bird': ['parrot', 'eagle', 'crow', 'peacock', 'penguin', 'owl', 'sparrow', 'duck'], 'fish': ['shark', 'salmon', 'tuna', 'sardine'], 'reptile': ['snake', 'lizard', 'turtle', 'crocodile'], 'amphibian': ['frog', 'toad', 'salamander'], 'insect': ['ant', 'bee', 'butterfly', 'mosquito', 'beetle']}
PLANTS = {'tree': ['mango', 'banyan', 'coconut', 'neem'], 'flower': ['rose', 'lotus', 'jasmine', 'lily']}
JOBS = ['farmer', 'pilot', 'chef', 'engineer', 'artist', 'lawyer', 'singer', 'writer', 'nurse', 'driver', 'painter', 'dancer', 'carpenter', 'tailor', 'scientist', 'soldier']
OPPOSITES = [('excited', 'bored'), ('proud', 'ashamed'), ('hopeful', 'hopeless'), ('relaxed', 'nervous'), ('confident', 'shy'), ('kind', 'cruel'), ('brave', 'cowardly'), ('smart', 'foolish'), ('lazy', 'hardworking'), ('polite', 'rude'), ('generous', 'greedy'), ('quiet', 'loud'), ('careful', 'careless'), ('fast', 'slow'), ('heavy', 'light'), ('wet', 'dry')]
ORDERS = [('bigger than', 'smaller than'), ('faster than', 'slower than'), ('heavier than', 'lighter than'), ('smarter than', 'dumber than'), ('north of', 'south of'), ('east of', 'west of'), ('above', 'below'), ('senior to', 'junior to')]


def _broken(items):
    """Rules whose sentence the grammar could not read (they would do nothing)."""
    bad = 0
    for item in items:
        if isinstance(item, Condition):
            bad += item.expr is None
            bad += _broken(item.true) + _broken(item.false) + _broken(item.unknown)
        elif item[0] in ("ASSERT", "ANSWER"):
            bad += item[1] is None
        elif item[0] == "ASK":
            bad += (item[1] is None) + _broken(item[2])
    return bad


def _art(w):
    return ("an " if w[0] in "aeiou" else "a ") + w


def cases():
    for group, top in ((CLASSES, "animal"), (PLANTS, "plant")):
        for middle, kinds in group.items():
            for k in kinds:
                yield (f"sam is {_art(k)}", [(f"is sam {_art(middle)}", "True"),
                       (f"is sam {_art(top)}", "True"), ("is sam an organism", "True")])
    yield ("sam is a dog", [("is sam a cat", "False"), ("is sam a bird", "False"),
                            ("is sam a plant", "False")])
    for j in JOBS:
        yield (f"sam is {_art(j)}", [("is sam a person", "True"), ("is sam an adult", "True"),
                                     ("is sam a baby", "False")])
    for a, b in OPPOSITES:
        yield (f"sam is {a}", [(f"is sam {b}", "False")])
        yield (f"sam is {b}", [(f"is sam {a}", "False")])
    for a, b in ORDERS:
        say = lambda w: w if " " in w or w in ("above", "below") else w + " than"
        yield (f"john is {say(a)} bob\nbob is {say(a)} tom",
               [(f"is john {say(a)} tom", "True"), (f"is tom {say(b)} john", "True"),
                (f"is tom {say(a)} john", "False")])
    yield ("john is a senior\nmary is a baby",
           [("is john older than mary", "True"), ("is mary young", "True")])
    yield ("mary is feverish", [("is mary sick", "True"), ("is mary healthy", "False")])


def run():
    failures, total = [], 1
    if _broken(parse(RULES)):
        failures.append(f"{_broken(parse(RULES))} rule sentences do not parse")
    for context, questions in cases():
        got = answer(context + "\n\n" + "\n".join(q for q, _ in questions)).split("\n")
        total += len(questions)
        if got != [w for _, w in questions]:
            failures.append(f"{context!r}: {got}")
    print(f"rule checks: {total - len(failures)} of {total} passed")
    for f in failures:
        print(" ", f)
    return not failures
