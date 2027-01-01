"""A small grammar for rules: English -> conditions and conclusions over variables.

    if / when C (then | , | nothing) D          D if C
    every girl who has a husband is happy       anyone who ... is ...
    girls who have a husband are happy          no dog is a cat

A clause is  subject + predicate.  "someone" as a subject is always the same
person (x); "somebody" as an object is a further person; "someone else" is a
different one; "the girl", "they", "she", "the other" point back.
"""
import itertools
import re

from .base import NAMES, TreeNode
from .code import (ADJECTIVE_OF, CUSTOM_WORDS, RESERVED, VALID_NOUNS, VERB_VOCAB,
                   code)
from .sentences import KINDS, KIND_PLURALS, PLURAL, _clean


class Unsupported(ValueError):
    """A rule that was understood well enough to say why it cannot be used."""


COPULA = {"is", "are", "am", "was", "were"}
HAS = {"has", "have", "had"}
ATTITUDES = {w: base for base in ("think", "know", "say", "hope", "fear")
             for w in (base, base + "s")}
ATTITUDES.update({"thought": "think", "knew": "know", "said": "say", "believes": "think",
                  "believe": "think"})
VERBS = {}
for _base, _forms in {
        "kill": "kills killed murder murders murdered", "like": "likes liked",
        "love": "loves loved", "hate": "hates hated", "trust": "trusts trusted",
        "see": "sees saw seen", "teach": "teaches taught", "employ": "employs employed",
        "treat": "treats treated", "marry": "marries married", "meet": "meets met",
        "hit": "hits"}.items():
    VERBS.update({w: _base for w in [_base, *_forms.split()]})
DOERS = {"killer": "kill", "murderer": "kill", "lover": "love", "hater": "hate"}
NOUNS = {w: w for w in VALID_NOUNS - {"father", "mother", "friend"}}
NOUNS.update({"man": "boy", "woman": "girl", "male": "boy", "female": "girl",
              "lady": "girl", "guy": "boy"})
PLURALS = {**KIND_PLURALS, "people": "person", "men": "boy", "women": "girl",
           "boys": "boy", "girls": "girl"}
ADJ = {w: {"dead": "die", "alive": "live"}.get(w, w) for w in ADJECTIVE_OF.values()}
ADJ.update({"dead": "die", "alive": "live"})
ADJ.pop("die", None), ADJ.pop("live", None)
RELATIONS = {w for w in KINDS if len(KINDS[w]) == 1}
COMPARE = re.compile(r"(\w+er than|north of|south of|east of|west of|senior to|junior to|above|below)\b")
ANYBODY = {"someone", "somebody", "anyone", "anybody", "everyone", "everybody"}
PRONOUNS = {"they", "he", "she", "them", "him", "her"}
VARIABLES = ("x", "y", "z", "w") + tuple(f"k{i}" for i in range(1, 21))
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "1": 1, "2": 2, "3": 3, "4": 4}
MAX_WAYS = 20            # how many alternatives one condition may expand into


def _node(name, *children):
    return TreeNode(name, list(children))


def _noun(word):
    return NOUNS.get(word) or PLURALS.get(word)


class Parser:
    """One rule's words and the people it talks about."""

    def __init__(self):
        self.vars = []           # variables in order of appearance
        self.slots = {}          # "x", "other", "third", or a letter -> variable
        self.kinds = {}          # noun -> variable, for "the girl"
        self.distinct = []
        self.extra = []          # conditions implied by noun phrases
        self.subject = None      # of the current clause

    # -- people ----------------------------------------------------------
    def new(self, slot=None):
        if slot in self.slots:
            return self.slots[slot]
        free = [v for v in VARIABLES if v not in self.vars
                and v not in self.slots.values()]
        if not free:
            raise Unsupported("that rule mentions too many people")
        var = slot if slot in ("x", "y", "z", "w") and slot not in self.vars else free[0]
        if slot in ("other", "third"):
            self.distinct += [(v, var) for v in self.vars]
        self.vars.append(var)
        if slot:
            self.slots[slot] = var
        return var

    def pronoun(self, word, as_subject):
        if not self.vars:
            if as_subject and word == "they":
                return self.new("x")
            raise Unsupported(f"i do not know who \"{word}\" is in that rule")
        sex = {"he": "boy", "him": "boy", "his": "boy", "she": "girl", "her": "girl"}.get(word)
        if sex in self.kinds:
            return self.kinds[sex]
        if as_subject:
            return self.slots.get("x", self.vars[0])
        others = [v for v in self.vars if v != self.subject]
        return others[0] if others else self.vars[0]

    # -- noun phrases ----------------------------------------------------
    def np(self, w, i, as_subject=False):
        """Read a noun phrase at w[i].  Returns (term, next position)."""
        term, i = self._np(w, i, as_subject)
        # possessive chains: "someone's friend", "y's mother"
        while i < len(w) and w[i] in RELATIONS and getattr(term, "owns", False):
            var = self.new()
            self.extra.append(_node("equal", _node(var), _node(w[i], _node(term.name))))
            term = _node(var)
            term.owns = w[i].endswith("'s")
            i += 1
        return term, i

    def _np(self, w, i, as_subject):
        if i >= len(w):
            raise Unsupported("a part of that rule is missing")
        word = w[i]
        owns = word.endswith("'s")
        word = word[:-2] if owns else word

        def done(name, nxt, possessive=owns):
            term = _node(name)
            term.owns = possessive
            return term, nxt

        two = " ".join(w[i:i + 2])
        m = re.fullmatch(r"(someone|somebody|anyone|anybody) else('s)?", two)
        if m or two.removesuffix("'s") in ("another person", "another one"):
            return done(self.new("other"), i + 2, two.endswith("'s"))
        if " ".join(w[i:i + 3]).removesuffix("'s") in ("a third person", "a third one"):
            return done(self.new("third"), i + 3, w[i + 2].endswith("'s"))
        if two.removesuffix("'s") in ("the other", "the others"):
            n = i + 2 + (i + 2 < len(w) and w[i + 2].removesuffix("'s") in ("person", "one"))
            if len(self.vars) < 2:
                raise Unsupported("there is no \"other\" person in that rule yet")
            return done(next(v for v in self.vars if v != self.subject), n,
                        w[n - 1].endswith("'s"))
        if word in ANYBODY:
            # same person when it is the subject, a further one otherwise
            return done(self.new("x") if as_subject else self.new(), i + 1)
        if word in ("x", "y", "z", "w"):
            return done(self.new(word), i + 1)
        if word in ("their", "his") or (word == "her" and i + 1 < len(w)
                                        and w[i + 1] in RELATIONS):
            return done(self.pronoun(word, True), i + 1, True)
        if word in ("themselves", "himself", "herself"):
            return done(self.subject, i + 1)
        if word in PRONOUNS:
            return done(self.pronoun(word, as_subject), i + 1)
        if word in ("i", "me"):
            return done("i", i + 1)
        if word == "my":
            return done("i", i + 1, True)
        if word in ("you", "your"):
            return done("you", i + 1, owns or word == "your")
        if word in NAMES:
            return done(word, i + 1)
        if word in ("the", "that"):
            j = i + 1
            while j < len(w) and w[j] in ADJ:
                j += 1
            if j < len(w):
                noun = w[j].removesuffix("'s")
                if _noun(noun) in self.kinds:
                    return done(self.kinds[_noun(noun)], j + 1, w[j].endswith("'s"))
                if _noun(noun) == "person" and self.vars:
                    return done(self.vars[0], j + 1, w[j].endswith("'s"))
            if j < len(w) and not self.vars and _noun(w[j].removesuffix("'s")):
                noun = _noun(w[j].removesuffix("'s"))
                var = self.kinds[noun] = self.new("x")
                if noun != "person":
                    self.extra.append(_node(noun, _node(var)))
                self.extra += [_node(ADJ[a], _node(var)) for a in w[i + 1:j]]
                return done(var, j + 1, w[j].endswith("'s"))
            raise Unsupported(f"i do not know who \"{' '.join(w[i:j + 1])}\" is in that rule")
        if word in ("a", "an", "some", "any", "another"):
            j, adjectives = i + 1, []
            while j < len(w) and w[j] in ADJ:
                adjectives.append(ADJ[w[j]])
                j += 1
            if j < len(w):
                last = w[j].removesuffix("'s")
                noun = _noun(last)
                if noun:
                    var = self.new("x") if as_subject and not self.vars else self.new()
                    self.kinds.setdefault(noun, var)
                    if noun != "person":
                        self.extra.append(_node(noun, _node(var)))
                    self.extra += [_node(a, _node(var)) for a in adjectives]
                    return self._who(w, j + 1, var, w[j].endswith("'s"))
        raise Unsupported(f"i cannot read \"{' '.join(w[i:i + 3])}\" in that rule")

    def _who(self, w, i, var, owns=False):
        """An optional "who ..." after a noun phrase."""
        if i < len(w) and w[i] in ("who", "that") and i + 1 < len(w) \
                and (w[i] == "who" or w[i + 1] in COPULA | HAS):
            saved, self.subject = self.subject, var
            atoms, i = self.predicate(w, i + 1, var)
            self.extra += atoms
            self.subject = saved
        term = _node(var)
        term.owns = owns
        return term, i

    # -- predicates ------------------------------------------------------
    def predicate(self, w, i, s):
        """Read what is said about s.  Returns ([atoms], next position)."""
        negated = False
        word = w[i] if i < len(w) else ""

        def skip_not(j):
            nonlocal negated
            while j < len(w) and w[j] in ("not", "never"):
                negated, j = True, j + 1
            return j

        known = len(self.vars)
        if word in ("not", "never") and i + 1 < len(w) and (w[i + 1] in ADJ or w[i + 1] in ("a", "an")):
            atoms, i = self.being(w, skip_not(i), s)
        elif word in ("does", "do", "did", "never", "not"):
            i = skip_not(i + (word not in ("never", "not")))
            word = w[i] if i < len(w) else ""
            if word in HAS:
                atoms, i = self.having(w, i + 1, s)
            elif word in ATTITUDES:
                atoms, i = self.attitude(w, i, s)
            else:
                atoms, i = self.action(w, i, s)
        elif word in COPULA:
            atoms, i = self.being(w, skip_not(i + 1), s)
        elif word in HAS:
            j = skip_not(i + 1)
            if j < len(w) and (w[j] in VERBS or w[j] in ("died", "been")):
                atoms, i = (self.being(w, j + 1, s) if w[j] == "been"
                            else self.action(w, j, s))
            else:
                atoms, i = self.having(w, j, s)
        elif word in ATTITUDES:
            atoms, i = self.attitude(w, i, s)
        else:
            atoms, i = self.action(w, i, s)
        if negated:
            # letters and "someone else" name a person; "anyone" does not
            if len(atoms) != 1 or any(v not in self.slots.values() for v in self.vars[known:]):
                raise Unsupported("i cannot use \"not\" about someone unnamed (such as "
                                  "\"has not killed anyone\"): i cannot know that")
            atoms = [_node("not", atoms[0])]
        return atoms, i

    def action(self, w, i, s):
        word = w[i] if i < len(w) else ""
        if word in ("dies", "die", "died"):
            return [_node("die", _node(s))], i + 1
        if word not in VERBS:
            raise Unsupported(f"i cannot read \"{' '.join(w[i:i + 3]) or 'that'}\" in that rule")
        other, i = self.np(w, i + 1)
        if VERBS[word] == "marry":         # marriage is stored as the spouse link
            return [_node("equal", _node(s), _node("spouse", other))], i
        return [_node(VERBS[word], _node(s), other)], i

    def attitude(self, w, i, s):
        verb = ATTITUDES[w[i]]
        i += 1 + (i + 1 < len(w) and w[i + 1] == "that")
        outer, mark = self.subject, len(self.extra)
        who, i = self.np(w, i, True) if i < len(w) else (None, i)
        if who is None:
            raise Unsupported("the belief in that rule is unfinished")
        self.subject = who.name
        atoms, i = self.predicate(w, i, who.name)
        self.subject = outer
        if len(atoms) != 1 or len(self.extra) != mark:
            raise Unsupported("a belief inside a rule must be one simple statement")
        return [_node(verb, _node(s), atoms[0])], i

    def having(self, w, i, s):
        if i < len(w) and w[i] == "no":
            raise Unsupported("i cannot test for having no one: not hearing of a person "
                              "does not mean there is none")
        if " ".join(w[i:i + 2]) == "at most" or " ".join(w[i:i + 1]) == "exactly":
            raise Unsupported("i can only count \"at least\": there may be people you have "
                              "not told me about")
        if " ".join(w[i:i + 2]) == "at least":
            i += 2
        count = 1
        if i < len(w) and w[i] in NUMBERS:
            count, i = NUMBERS[w[i]], i + 1
        elif i < len(w) and w[i] in ("a", "an", "some", "another", "any"):
            i += 1
        adjectives = []
        while i < len(w) and w[i] in ADJ:
            adjectives.append(ADJ[w[i]])
            i += 1
        word = w[i] if i < len(w) else ""
        rel = word if word in RELATIONS else PLURAL.get(word)
        if rel not in RELATIONS:
            raise Unsupported(f"i cannot read \"has {word}\" in that rule")
        people, atoms = [], []
        for _ in range(count):
            var = self.new()
            self.distinct += [(other, var) for other in people]     # two means two people
            people.append(var)
            atoms.append(_node("equal", _node(var), _node(rel, _node(s))))
            atoms += [_node(a, _node(var)) for a in adjectives]
            _, end = self._who(w, i + 1, var)            # "... friends who are rich"
        i = end
        if i < len(w) and w[i] == "named":
            name, i = self.np(w, i + 1)
            atoms.append(_node("equal", _node(people[-1]), name))
        return atoms, i

    def being(self, w, i, s):
        subject = _node(s)
        rest = " ".join(w[i:])
        m = COMPARE.match(rest)
        if m:
            other, j = self.np(w, i + len(m[1].split()))
            shape = code(f"x is {m[1]} y")
            return [_node(shape.name, subject, other)], j
        for phrase, rel in (("married to", "spouse"), ("friends with", "friend")):
            if rest.startswith(phrase):
                other, j = self.np(w, i + 2)
                return [_node("equal", subject, _node(rel, other))], j
        if i < len(w) and w[i] in ADJ:
            return [_node(ADJ[w[i]], subject)], i + 1
        if i < len(w) and w[i] in VERBS and i + 1 < len(w) and w[i + 1] == "by":
            other, j = self.np(w, i + 2)
            return [_node(VERBS[w[i]], other, subject)], j
        # "a friend of bob", "the wife of someone"
        j = i + (i < len(w) and w[i] in ("a", "an", "the"))
        if j + 1 < len(w) and w[j] in RELATIONS and w[j + 1] == "of":
            other, k = self.np(w, j + 2)
            return [_node("equal", subject, _node(w[j], other))], k
        if i < len(w) and w[i] in ("a", "an"):
            j, adjectives = i + 1, []
            while j < len(w) and w[j] in ADJ:
                adjectives.append(_node(ADJ[w[j]], subject))
                j += 1
            word = w[j] if j < len(w) else ""
            if word in DOERS:
                if j + 2 < len(w) and w[j + 1] == "of":
                    other, k = self.np(w, j + 2)
                else:
                    other, k = _node(self.new()), j + 1
                return adjectives + [_node(DOERS[word], subject, other)], k
            if _noun(word):
                self.kinds.setdefault(_noun(word), s)
                mark = len(self.extra)
                _, k = self._who(w, j + 1, s)
                atoms = [_node(_noun(word), subject)]
                atoms += adjectives + self.extra[mark:]
                del self.extra[mark:]
                return atoms, k
            if word in RELATIONS:                  # "is a father": of somebody
                var = self.new()
                return adjectives + [_node("equal", subject, _node(word, _node(var)))], j + 1
        if i < len(w) and _noun(w[i]) and w[i] in PLURALS:
            return [_node(_noun(w[i]), subject)], i + 1
        owner, j = self._np(w, i, False)           # "bob's wife", "my brother"
        if owner.owns and j < len(w) and w[j] in RELATIONS:
            return [_node("equal", subject, _node(w[j], _node(owner.name)))], j + 1
        raise Unsupported(f"i cannot read \"is {rest}\" in that rule")

    # -- clauses ---------------------------------------------------------
    def clauses(self, words):
        """"x is rich, famous and has a friend" -> atoms."""
        atoms, i, verb = [], 0, "is"
        while i < len(words):
            if words[i] in ("and", "but", ",", "either", "both"):
                i += 1
                continue
            mark = len(self.extra)
            first = words[i]
            elided = first in COPULA | HAS | {"does", "did", "not", "never"} or (
                first in VERBS or first in ATTITUDES or first in ("dies", "died"))
            bare = first in ADJ or (first in ("a", "an") and self.subject is not None
                                    and not self._starts_clause(words, i))
            owned = i > 0 and first in ("a", "an") and any(
                words[j] in HAS for j in range(i)) and not any(
                words[j] in COPULA and words[j - 1] not in ("who", "that") for j in range(1, i)
            ) and not self._starts_clause(words, i) and self._is_kin(words, i)
            if owned:
                found, i = self.having(words, i, self.subject)
            elif elided or bare:
                if self.subject is None:
                    raise Unsupported("i do not know who that rule is about")
                found, i = (self.being(words, i, self.subject) if bare
                            else self.predicate(words, i, self.subject))
            else:
                who, i = self.np(words, i, True)
                self.subject = who.name
                if i < len(words) and words[i] not in ("and", "but", ",", "or"):
                    found, i = self.predicate(words, i, who.name)
                else:
                    found = []
            atoms += self.extra[mark:] + found
            del self.extra[mark:]
            if i < len(words) and words[i] not in ("and", "but", ",", "who"):
                raise Unsupported(f"i cannot read \"{' '.join(words[i:])}\" in that rule")
        if self.extra:
            atoms = self.extra + atoms
            self.extra = []
        return atoms

    def _is_kin(self, words, i):
        j = i + 1
        while j < len(words) and words[j] in ADJ:
            j += 1
        return j < len(words) and words[j] in RELATIONS

    def _starts_clause(self, words, i):
        """Is "a girl ..." here a new subject rather than "(is) a girl"?"""
        j = i + 1
        while j < len(words) and words[j] in ADJ:
            j += 1
        return j + 1 < len(words) and words[j + 1] in COPULA | HAS | set(VERBS) | {"who", "does"}


# -- splitting a sentence into its two halves ---------------------------
def _words(text):
    text = _clean(text)
    text = re.sub(r"\b(\w+) and (\w+) are (friend|neighbor|classmate|colleague|enemy)s?\b",
                  r"\1 is \2's \3", text)
    text = re.sub(r"\b(\w+) and (\w+) are married\b", r"\1 is married to \2", text)
    return text.split()


def split_rule(sentence):
    """-> list of possible (parts-in-reading-order, condition index), or None."""
    if sentence.strip().endswith("?"):
        return None
    if re.match(r"\s*define \w+ as ", sentence.lower()):
        return [((sentence, None), None)]
    text = " ".join(re.sub(r"[.!]+", " ", sentence.lower().replace("\u2019", "'")).split())
    if re.match(r"(?:forget|tell|do|does|is|are|am|did|can|could|what|who|why|how|suppose|"
                r"i wonder|i do not know)\b", text):
        return None
    m = re.fullmatch(r"(?:if|when|whenever) (.+)", text)
    if m:
        body = m[1]
        if " then " in body:
            a, b = body.split(" then ", 1)
            return [((a, b), 0)]
        words = body.split()
        # no "then": try a comma first, then every place a new clause could start
        cuts = [i + 1 for i, w in enumerate(words) if w.endswith(",")][::-1]
        cuts += [i for i in range(len(words) - 2, 0, -1)
                 if words[i] in PRONOUNS | ANYBODY | NAMES | {"the", "i", "you", "x", "y"}]
        return [((" ".join(words[:i]).rstrip(", "), " ".join(words[i:])), 0) for i in cuts] \
            or [((body, ""), 0)]
    first = text.split(" ", 1)[0] if text else ""
    second = text.split()[1] if len(text.split()) > 1 else ""
    quantified = (
        (first in ("every", "all", "each", "any", "no", "a", "an")
         and any(_noun(w) for w in text.split()[1:4]))
        or first in ("anyone", "anybody", "everyone", "everybody", "whoever")
        or (first in PLURALS and second in ("who", "are", "that"))
        or (first in ("someone", "somebody") and second == "who"))
    m = re.fullmatch(r"(.+?) (?:if|when|whenever) (.+)", text)
    if m:
        return [((m[1], m[2]), 1)]
    if quantified:
        return [((text, None), None)]
    return None


def _quantified(text, parser):
    """"every girl who has a husband is happy" -> (conditions, conclusions)."""
    words = _words(text)
    first = words[0]
    negative = first == "no"
    if first in ("every", "all", "each", "any", "no", "a", "an"):
        words = words[1:]
    if first == "whoever":
        words = ["anyone", "who"] + words[1:]
    var = parser.new("x")
    i, adjectives = 0, []
    while i < len(words) and words[i] in ADJ:
        adjectives.append(_node(ADJ[words[i]], _node(var)))
        i += 1
    head = words[i] if i < len(words) else ""
    if head in ANYBODY or _noun(head) == "person":
        noun = []
    elif _noun(head):
        parser.kinds[_noun(head)] = var
        noun = [_node(_noun(head), _node(var))]
    else:
        raise Unsupported(f"i do not know what \"{head}\" are")
    conditions = noun + adjectives
    i += 1
    parser.subject = var
    while i < len(words) and words[i] in ("who", "that", "and"):
        mark = len(parser.extra)
        j = i + 1
        bare = words[i] == "and" and j < len(words) and words[j] in ADJ
        atoms, i = (parser.being if bare else parser.predicate)(words, j, var)
        conditions += parser.extra[mark:] + atoms
        del parser.extra[mark:]
    known = len(parser.vars)
    atoms, i = parser.predicate(words, i, var)
    rest = words[i:]
    conclusions = parser.extra + atoms
    parser.extra = []
    if rest:
        if rest[0] != "and":
            raise Unsupported(f"i cannot read \"{' '.join(rest)}\" in that rule")
        conclusions += parser.clauses(rest)
    if negative:
        conclusions = [_node("not", a) for a in conclusions]
    if len(parser.vars) > known and any(v not in _names(conditions)
                                        for v in _names(conclusions)):
        raise Unsupported("the conclusion mentions someone the condition does not")
    return [conditions], conclusions


def _walk(tree):
    yield tree
    for child in tree.children:
        yield from _walk(child)


def _names(trees):
    return {n.name for t in trees for n in _walk(t) if not n.children and n.name in VARIABLES}


QUANTIFIERS = {"every", "all", "each", "any", "no", "a", "an", "anyone", "anybody",
               "everyone", "everybody", "whoever"}


def _options(words):
    """Split a condition at "or"."""
    options = [[]]
    for w in words:
        if w == "or":
            options.append([])
        else:
            options[-1].append(w)
    return options


def expand_logic(text):
    """Brackets and "at least 2 of (a, b, c)" -> the plain alternatives."""
    def choose(m):
        n = NUMBERS.get(m[1])
        items = [i.strip() for i in m[2].split(",") if i.strip()]
        if n is None or n > len(items):
            raise Unsupported(f"i cannot take at least {m[1]} of {len(items)} things")
        ways = [" and ".join(c) for c in itertools.combinations(items, n)]
        return "(" + " or ".join(ways) + ")"

    text = re.sub(r"\bat least (\w+) of \(([^()]*)\)", choose, text)
    done, todo = [], [text]
    while todo:
        t = todo.pop(0)
        m = re.search(r"\(([^()]*)\)", t)        # an innermost bracket
        if not m:
            if "(" in t or ")" in t:
                raise Unsupported("the brackets in that rule do not match")
            done.append(" ".join(t.split()))
            continue
        todo += [t[:m.start()] + o + t[m.end():] for o in re.split(r"\bor\b", m[1])]
        if len(todo) + len(done) > MAX_WAYS:
            raise Unsupported("that condition has too many alternatives; split it into rules")
    return done


def usable_word(word):
    """Can this become a new describing word?"""
    if word in CUSTOM_WORDS:
        return True
    return (word.isalpha() and len(word) > 2 and word not in RESERVED | NAMES | VERB_VOCAB
            and word not in NOUNS and word not in PLURALS and word not in RELATIONS
            and word not in ADJ)


def _add_word(word):
    CUSTOM_WORDS.add(word)
    ADJECTIVE_OF[word] = word
    ADJ[word] = word
    RESERVED.add(word)


def _drop_word(word):
    CUSTOM_WORDS.discard(word)
    ADJECTIVE_OF.pop(word, None)
    ADJ.pop(word, None)
    RESERVED.discard(word)


def with_subject(option):
    """"rich and famous" / "has a friend" -> the same, said about "someone"."""
    words = option.split()
    first = words[0] if words else ""
    if first in ADJ or (first in ("a", "an") and not Parser()._starts_clause(words, 0)):
        return "someone is " + option
    if first in COPULA | HAS | set(VERBS) | set(ATTITUDES) | {"does", "did", "not", "never"}:
        return "someone " + option
    return option


DEFINE = re.compile(r"define (\w+) as (.+)")


def _define(m):
    word, body = m[1], re.sub(r"^(?:(?:someone|anyone) (?:who )?|being )", "", m[2])
    if not usable_word(word):
        raise Unsupported(f"i cannot use \"{word}\" as a new word: it already means something")
    if word in re.findall(r"\w+", body):
        raise Unsupported(f"\"{word}\" cannot be defined by itself")
    options = list(dict.fromkeys(with_subject(o.strip()) for way in expand_logic(body)
                                 for o in re.split(r"\bor\b", way)))
    new = word not in CUSTOM_WORDS
    _add_word(word)
    try:
        return parse_rule(f"if {' or '.join(options)} then they are {word}")
    except Unsupported:
        if new:
            _drop_word(word)
        raise


def _read(parts, cond_index):
    parser = Parser()
    if cond_index is None:
        alternatives, conclusions = _quantified(parts[0], parser)
    elif cond_index == 1 and _words(parts[0])[0] in QUANTIFIERS | set(PLURALS):
        # "every girl is happy if she has a husband"
        (base,), conclusions = _quantified(parts[0], parser)
        alternatives = []
        for option in _options(_words(parts[1])):
            parser.subject = parser.slots["x"]
            alternatives.append(base + parser.clauses(option))
    else:
        alternatives, conclusions = [], []
        for number, part in enumerate(parts):
            words = _words(part)
            if not words:
                raise Unsupported("one half of that rule is missing")
            parser.subject = None
            if number != cond_index:
                if "or" in words:
                    raise Unsupported("a rule cannot conclude \"this or that\", because i "
                                      "would not know which")
                conclusions = parser.clauses(words)
                continue
            about = None
            found = [tuple(o) for way in expand_logic(part) for o in _options(_words(way))]
            for option in map(list, dict.fromkeys(found)):   # each way once
                if option and (option[0] in ADJ or option[0] in COPULA | HAS or (
                        option[0] in ("a", "an") and about
                        and not parser._starts_clause(option, 0))):
                    parser.subject = about
                else:
                    parser.subject = None
                alternatives.append(parser.clauses(option))
                about = about or parser.subject
    if not conclusions or not all(alternatives):
        raise Unsupported("that rule needs both a condition and a conclusion")
    for atoms in alternatives:
        if any(a in atoms[:i] for i, a in enumerate(atoms)):
            raise Unsupported("that rule says the same thing twice, so \"they\" and \"them\" "
                              "are unclear; use x and y")
        loose = _names(conclusions) - _names(atoms)
        if loose:
            raise Unsupported("the conclusion mentions someone the condition does not (a "
                              "rule cannot invent an unnamed friend, mother or father): "
                              + ", ".join(sorted(loose)))
    used = _names(conclusions + [a for atoms in alternatives for a in atoms])
    distinct = [p for p in parser.distinct if set(p) <= used]
    return alternatives, conclusions, distinct


def parse_rule(sentence):
    """-> (alternatives, conclusions, distinct pairs).  Raises Unsupported."""
    m = DEFINE.fullmatch(" ".join(sentence.lower().replace("\u2019", "'").split()).rstrip(" .!"))
    if m:
        return _define(m)
    options = split_rule(sentence)
    if re.search(r"\bunless\b", sentence.lower()):
        raise Unsupported("i cannot use \"unless\"; say what must be true or not true")
    if re.search(r"\b(lying|mistaken|deluded)\b", sentence.lower()):
        raise Unsupported("rules cannot test lying or being mistaken yet")
    error = None
    for parts, cond_index in options:
        try:
            return _read(parts, cond_index)
        except Unsupported as e:
            error = error or e
        except Exception:
            error = error or Unsupported("i cannot read that rule")
    raise error


# -- back into English ----------------------------------------------------
def _third(verb):
    return verb + ("es" if verb.endswith(("ch", "s")) else "s") if verb != "marry" else "marries"


def say(tree, names=None, negated=False):
    """An atom as a clause; variables are shown through `names`."""
    names = names or {}
    if tree.name == "not":
        return say(tree.children[0], names, True)

    def who(n):
        if n.children:
            return f"{who(n.children[0])}'s {n.name}".replace("i's", "my").replace("you's", "your")
        return names.get(n.name, n.name)

    c = tree.children
    subject = who(c[0])
    be = {"i": "am", "you": "are"}.get(subject, "is")
    no = " not" if negated else ""
    if tree.name == "equal":
        return f"{subject} {be}{no} {who(c[1])}"
    if tree.name in ATTITUDES.values() and len(c) == 2 and c[1].children:
        verb = f"does not {tree.name}" if negated else _third(tree.name)
        return f"{subject} {verb} that {say(c[1], names)}"
    if len(c) == 1:
        word = {"die": "dead", "live": "alive"}.get(tree.name, tree.name)
        if word in NOUNS:
            word = ("an " if word[0] in "aeiou" else "a ") + word
        return f"{subject} {be}{no} {word}"
    if tree.name in VERBS.values():
        verb = f"does not {tree.name}" if negated else _third(tree.name)
        return f"{subject} {verb} {who(c[1])}"
    link = tree.name if " " in tree.name else (
        f"{tree.name} to" if tree.name in ("senior", "junior") else
        tree.name if tree.name in ("above", "below") else f"{tree.name} than")
    return f"{subject} {be}{no} {link} {who(c[1])}"


def paraphrase(parsed):
    alternatives, conclusions, distinct = parsed
    text = "if " + ", or if ".join(" and ".join(map(say, a)) for a in alternatives)
    if distinct:
        text += " (" + ", ".join(f"{a} and {b} different" for a, b in distinct) + ")"
    return text + ", then " + " and ".join(map(say, conclusions))
