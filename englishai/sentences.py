"""Sentence types that need more than one tree, or more than one lookup.

code.py turns one sentence into one tree.  This module sits on top of it:
compound sentences, lists, tag and either/or questions, counting, "why".
It only uses code() and the Table's public methods.
"""
import copy
import re

from .base import NAMES, TreeNode
from .code import (ADJECTIVE_OF, NeedGender, actor, as_question, code, is_question,
                   normalize, term_text, yes_no, ROLE_NOUNS, VALID_NOUNS, _gender, _is_actor, _owner)
from .infer import swap_pronouns


class Unclear(ValueError):
    """The sentence was read, but cannot be stored or answered as written."""


KINDS = {"parent": ("father", "mother"), "child": ("son", "daughter"),
         "sibling": ("brother", "sister"), "sister": ("sister",),
         "brother": ("brother",), "son": ("son",), "daughter": ("daughter",),
         "father": ("father",), "mother": ("mother",),
         "grandparent": ("grandfather", "grandmother"),
         "grandchild": ("grandson", "granddaughter"),
         "friend": ("friend",), "husband": ("husband",), "wife": ("wife",), "spouse": ("spouse",), "grandfather": ("grandfather",), "grandmother": ("grandmother",), "grandson": ("grandson",), "granddaughter": ("granddaughter",), "uncle": ("uncle",), "aunt": ("aunt",), "nephew": ("nephew",), "niece": ("niece",), "cousin": ("cousin",),
         "teacher": ("teacher",), "student": ("student",), "boss": ("boss",), "employee": ("employee",), "doctor": ("doctor",), "patient": ("patient",), "neighbor": ("neighbor",), "classmate": ("classmate",), "colleague": ("colleague",), "enemy": ("enemy",)}
PLURAL = {"parents": "parent", "children": "child", "kids": "child",
          "siblings": "sibling", "sisters": "sister", "brothers": "brother",
          "sons": "son", "daughters": "daughter",
          "friends": "friend", "husbands": "husband", "spouses": "spouse", "grandfathers": "grandfather", "grandmothers": "grandmother", "grandsons": "grandson", "granddaughters": "granddaughter", "uncles": "uncle", "aunts": "aunt", "nephews": "nephew", "nieces": "niece", "cousins": "cousin", "wives": "wife", "grandparents": "grandparent", "grandchildren": "grandchild",
          "teachers": "teacher", "students": "student", "bosses": "boss", "employees": "employee", "doctors": "doctor", "patients": "patient", "neighbors": "neighbor", "classmates": "classmate", "colleagues": "colleague", "enemies": "enemy"}
MANY = "|".join(PLURAL)
ONE = "|".join(KINDS)
VERBS = r"teaches|taught|teach|employs|employed|employ|treats|treated|treat|trusts|trusted|trust|likes|liked|like|marries|married|marry|meets|met|meet|hits|hit|kills|killed|kill|loves|loved|love|hates|hated|hate|sees|saw|see"
THINKING = {"think": "thinks", "thinks": "thinks", "thought": "thought",
            "know": "knows", "knows": "knows", "knew": "knew",
            "say": "says", "says": "says", "said": "said",
            "believe": "thinks", "believes": "thinks", "claim": "says",
            "claims": "says", "claimed": "said", "hope": "hopes", "hopes": "hopes",
            "hoped": "hoped", "fear": "fears", "fears": "fears", "feared": "feared"}
PREFIX = (r"(?:remember that|remember|did you know that|note that|you should know that|"
          r"by the way|also|and) ")


def _clean(text):
    """Like normalize(), but commas survive: lists need them."""
    text = text.lower().replace("\u2019", "'")
    parts = [normalize(p) for p in text.split(",")]
    return " , ".join(p for p in parts if p)


def _names(text):
    """"john, mary and bob" -> the three, or None if this is not a list."""
    items = [i for i in re.split(r" , (?:and )?| and ", text) if i]
    if len(items) > 1 and all(_is_actor(i.split()) for i in items):
        return items
    return None


def _be(subject):
    return "am" if subject == "i" else "are" if subject in ("you", "we", "they") else "is"


def _possessive(owner):
    """"alice's" or "my" -> the owner as a subject word, else None."""
    mine = {"my": "i", "your": "you", "his": "he", "her": "she", "our": "we", "their": "they"}
    words = owner.split()
    if words[-1] in mine:
        words[-1] = mine[words[-1]]
    elif words[-1].endswith("'s"):
        words[-1] = words[-1][:-2]
    else:
        return None
    return " ".join(words) if _is_actor(words) else None


# "dogs" -> "dog"; family and role plurals are handled by PLURAL instead
KIND_PLURALS = {w + ("es" if w.endswith(("s", "ch", "sh", "x")) else "s"): w
                for w in VALID_NOUNS - {"boy", "girl", "father", "mother", "friend"}
                - {"sheep", "deer", "fish", "salmon", "tuna"}}
KIND_PLURALS.update({"wolves": "wolf", "butterflies": "butterfly", "lilies": "lily",
                     "babies": "baby", "mosquitoes": "mosquito", "mangoes": "mango"})


# -- lists ------------------------------------------------------------------
def expand(text):
    """"lucy and emma are my sisters" -> two plain sentences.  None if no list."""
    m = re.fullmatch(r"neither (.+) nor (.+?) (is|are|was|were) (.+)", text)
    if m:
        return [f"{s} {_be(s)} not {m[4]}" for s in (m[1], m[2])]

    # owner first: "alice's parents are john and mary", "bob has two sons, a and b"
    m = (re.fullmatch(rf"(.+) ({MANY}) are( not)? (.+)", text)
         or None)
    if m and _possessive(m[1]) and _names(m[4]):
        noun = PLURAL[m[2]]
        return [f"{s} {_be(s)}{m[3] or ''} {m[1]} {noun}" for s in _names(m[4])]
    m = re.fullmatch(rf"(.+?) (?:has|have) (?:two |three |four )?({MANY})(?: named| called| ,)? (.+)", text)
    if m and _is_actor(m[1].split()) and _names(m[3]):
        noun = PLURAL[m[2]]
        return [f"{s} {_be(s)} {_owner(m[1])} {noun}" for s in _names(m[3])]

    # several subjects, one description
    m = re.fullmatch(r"(?:both )?(.+?) (are|were)(?: both| all)?( not)? (.+)", text)
    if m and _names(m[1]):
        people, neg, rest = _names(m[1]), m[3] or "", m[4]
        if rest in ("dead", "alive"):
            return [f"{s} {_be(s)}{neg} {rest}" for s in people]
        if rest in ("boys", "girls", "men", "women"):
            noun = {"boys": "boy", "men": "boy", "girls": "girl", "women": "girl"}[rest]
            return [f"{s} {_be(s)}{neg} a {noun}" for s in people]
        if rest in KIND_PLURALS:
            noun = KIND_PLURALS[rest]
            article = "an" if noun[0] in "aeiou" else "a"
            return [f"{s} {_be(s)}{neg} {article} {noun}" for s in people]
        owned = re.fullmatch(rf"(.+) ({MANY})", rest)
        if owned and _possessive(owned[1]):
            return [f"{s} {_be(s)}{neg} {owned[1]} {PLURAL[owned[2]]}" for s in people]
        if rest in ADJECTIVE_OF.values():
            return [f"{s} {_be(s)}{neg} {rest}" for s in people]
        if rest in ("sisters", "brothers", "friends", "cousins", "neighbors", "classmates", "colleagues", "enemies") and len(people) == 2:
            a, b = people
            noun = PLURAL[rest]
            return [f"{a} {_be(a)}{neg} {_owner(b)} {noun}",
                    f"{b} {_be(b)}{neg} {_owner(a)} {noun}"]
        if rest == "siblings" and len(people) > 2:
            return [f"{a} and {b} are{neg} siblings" for a, b in zip(people, people[1:])]
        return None

    # "john and bob do not think that ..."
    m = re.fullmatch(r"(?:both )?(.+?) (?:do|did) not (think|know|say|hope|fear) (?:that )?(.+)", text)
    if m and _names(m[1]):
        return [f"{s} {'do' if s in ('i', 'you') else 'does'} not {m[2]} that {m[3]}"
                for s in _names(m[1])]

    # several people think or say the same thing
    m = re.fullmatch(rf"(?:both )?(.+?) ({'|'.join(THINKING)}) (?:that )?(.+)", text)
    if m and _names(m[1]):
        past = {"thought", "knew", "said", "hoped", "feared"}
        out = []
        for s in _names(m[1]):
            verb = THINKING[m[2]]
            if s in ("i", "you", "we", "they") and verb not in past:
                verb = verb[:-1]
            out.append(f"{s} {verb} that {m[3]}")
        return out

    m = re.fullmatch(rf"(?:both )?(.+?) ({VERBS}) (.+)", text)
    if m:
        subjects, verb, objects = _names(m[1]), m[2], _names(m[3])
        if subjects and _is_actor(m[3].split()):
            done = (verb if verb.endswith("ed") or verb in ("saw", "met", "hit")
                    else "marries" if verb == "marry" else verb.rstrip("s") + "s")
            return [f"{s} {done if s not in ('i', 'you') else done.rstrip('s')} {m[3]}"
                    for s in subjects]
        if objects and _is_actor(m[1].split()):
            return [f"{m[1]} {verb} {o}" for o in objects]
    return None


def _nonsense(tree):
    """"john mary" parses as mary(john).  A name or family word is not a fact."""
    while tree.name == "not":
        tree = tree.children[0]
    return len(tree.children) < 2 and (
        not tree.children or tree.name in NAMES
        or (tree.name in KINDS and tree.name not in ROLE_NOUNS)
        or tree.name in ("i", "you", "he", "she", "we", "they"))


# -- clauses ----------------------------------------------------------------
def _statement(text, ask):
    """True if text reads as one complete statement."""
    try:
        tree = code(text, ask)
    except NeedGender:
        return True
    except (ValueError, TypeError, IndexError):
        return False
    if tree is None or is_question(tree):
        return False
    while tree.name == "not":
        tree = tree.children[0]
    if _nonsense(tree):
        return False
    if len(tree.children) == 2 and tree.name in ("think", "know", "say", "want", "equal"):
        return True
    # otherwise the parts must be people, not a chain such as dead(mary(john))
    try:
        for child in tree.children:
            term_text(child)
            if child.children and not _is_actor(term_text(child).split()):
                return False
    except (ValueError, TypeError):
        return False
    return True


def split_clauses(text, ask=None):
    """A message -> a list of single statements, in the order given."""
    text = re.sub(rf"^(?:{PREFIX})+", "", text).strip(" ,")
    if re.match(r"(if|when|unless) ", text):
        raise Unclear("i cannot store conditions yet")
    if " because " in f" {text} ":
        raise Unclear("i cannot store reasons; tell me the two facts one at a time")

    # "i killed my brother, bob": bob is the brother, not a second victim
    m = re.search(rf"\b(my|your|\w+'s) ({ONE})(?: ,)? (\w+)$", text)
    if m and m[3] in NAMES and text[:m.start()].strip():
        return [f"{m[3]} is {m[1]} {m[2]}", f"{text[:m.start()]}{m[3]}"]

    words = text.split()
    for i, word in enumerate(words):
        if word not in ("and", "but", ",", "while", "although"):
            continue
        j = i + 1
        while j < len(words) and words[j] in ("and", "but"):
            j += 1
        left, right = " ".join(words[:i]).strip(" ,"), " ".join(words[j:])
        if not left or not right:
            continue
        attitude = next((k for k, w in enumerate(left.split()) if w in THINKING), None)
        if attitude is not None and right.startswith("that "):
            right = " ".join(left.split()[:attitude + 1]) + " " + right
        shares = attitude is not None and word in ("and", ",") and not set(right.split()) & set(THINKING)
        if not _statement(left, ask):
            continue
        try:
            rest = split_clauses(right, ask)
        except Unclear:
            continue
        if not all(_statement(r, ask) or expand(r) for r in rest):
            continue
        if shares:
            holder = " ".join(left.split()[:attitude])
            raise Unclear(f"i cannot tell whether \"{right}\" is also what {holder} holds. "
                          f"say \"and that ...\" if it is, or use two sentences")
        return split_clauses(left, ask) + rest

    parts = expand(text)
    if parts:
        return parts
    if " or " in f" {text} ":
        raise Unclear("i cannot store \"either ... or\"")
    return [text]


def _resolve_pronouns(clauses, ask):
    """In "mary is dead but john thinks she is alive", "she" is mary."""
    seen, out = [], []
    for number, clause in enumerate(clauses):
        words = clause.split()
        if number:
            for i, w in enumerate(words):
                if w not in ("he", "she", "him", "her"):
                    continue
                sex = 0 if w in ("he", "him") else 1
                before = [x[:-2] if x.endswith("'s") else x for x in words[:i]]
                near = seen + [x for x in before if x in NAMES and x not in seen]
                match = [n for n in near if _gender(n, ask) == sex]
                if len(match) != 1:
                    raise Unclear(f"i do not know who \"{w}\" is here; use the name")
                owns = w == "her" and i + 1 < len(words) and words[i + 1] in KINDS
                words[i] = match[0] + ("'s" if owns else "")
        for w in words:
            name = w[:-2] if w.endswith("'s") else w
            if name not in seen and name in NAMES:
                seen.append(name)
        out.append(" ".join(words))
    return out


# -- telling ----------------------------------------------------------------
def tell(table, sentence):
    """Store a statement of any supported shape.  All of it, or none of it.

    Returns None on success, else the reason.  Reasons starting with
    "not understood" mean the words could not be read at all.
    """
    trial = copy.deepcopy(table)
    try:
        text = _clean(sentence)
        clauses = _resolve_pronouns(split_clauses(text, trial.question), trial.question)
        for clause in clauses:
            # one at a time: an earlier clause may say who is a boy or a girl
            tree = code(clause.replace(" , ", " "), ask=trial.question)
            if tree is None:
                return "not understood: no meaning found"
            if is_question(tree):
                return "that is a question, not a statement"
            if _nonsense(tree):
                return "not understood: that is not a whole sentence"
            bare = tree.children[0] if tree.name == "not" else tree
            if len(bare.children) == 1 and bare.name in trial.attitudes:
                return "not understood: that is not a whole sentence"
            if not trial.context(tree):
                return trial.last_error
    except (Unclear, NeedGender) as e:
        return str(e)
    except Exception as e:
        return f"not understood: {e or 'could not parse'}"
    table.copy_table(trial)
    return None


# -- asking -----------------------------------------------------------------
TAG = (r"right|correct|true|yes|no|is that (?:right|true)|"
       r"(?:is|are|am|does|do|did|was)(?:n't| not)? (?:it|he|she|they|i|you)(?: not)?")


def _lookup(table, owner, kind):
    """Names of owner's parents / sisters / ..., one per person."""
    found = []
    for rel in KINDS[kind]:
        tree = code(f"who is {_owner(owner)} {rel}")
        for item in table.ask(tree) or []:
            if " " in item:                       # a description, not a name
                continue
            same = any(table.question(TreeNode("equal", [
                actor([_unswap(item)])["tree"], actor([_unswap(other)])["tree"]
            ]).fx("question")) is True for other in found)
            if not same:
                found.append(item)
    return found


def _unswap(word):
    """Answers speak to the user; turn their "you"/"i" back round."""
    return {"you": "i", "i": "you"}.get(word, word)


def _shown(owner):
    """The owner as i would say it back: "i" -> "you"."""
    return swap_pronouns(actor(owner.split())["tree"])


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _all(values):
    if all(v is True for v in values):
        return True
    return False if any(v is False for v in values) else None


def ask(table, sentence):
    """Answer the question types that one tree cannot express.

    Returns ("value", True / False / None), ("text", sentence), or None if this
    is not one of them (use code() and the table as usual).
    """
    raw = sentence.strip().lower().replace("\u2019", "'")
    try:
        # "mary is dead, right?"
        m = re.fullmatch(rf"(.+?),\s*(?:{TAG})\s*\?", raw)
        if m:
            tree = code(m[1], ask=table.question)
            question = None if tree is None else as_question(tree)
            return None if question is None else ("value", yes_no(table, question))

        text = _clean(raw)
        flat = text.replace(" , ", " ")

        # "is it true that john and mary are alive"
        m = re.fullmatch(r"(?:is it true that|tell me (?:if|whether)) (.+)", text)
        if m:
            parts = split_clauses(m[1], table.question)
            if len(parts) > 1:
                trees = [code(p, ask=table.question) for p in parts]
                return ("value", _all([yes_no(table, as_question(t)) for t in trees]))

        m = re.fullmatch(r"(?:is|am|are|was) (.+?) (dead|alive|a boy|a girl) or (dead|alive|a boy|a girl)", flat)
        if m and _is_actor(m[1].split()):
            for option in (m[2], m[3]):
                if yes_no(table, code(f"{m[1]} {_be(m[1])} {option}").fx("question")) is True:
                    subject = term_text(_shown(m[1]))
                    return ("text", f"{subject} {_be(subject)} {option}")
            return ("text", "i do not know which")

        m = re.fullmatch(rf"who (?:is|are) (.+) ({MANY})", flat)
        if m and _possessive(m[1]):
            owner = _possessive(m[1])
            found = _lookup(table, owner, PLURAL[m[2]])
            whose = term_text(TreeNode(m[2], [_shown(owner)]))
            if not found:
                return ("text", f"i do not know who {whose} are")
            if len(found) == 1:
                return ("text", f"i only know of one: {found[0]}")
            return ("text", f"{whose} are {_join(found)}")

        m = re.fullmatch(rf"(?:does|do) (.+?) have (?:a |an |any )?({ONE}|{MANY})", flat)
        if m and _is_actor(m[1].split()):
            found = _lookup(table, m[1], PLURAL.get(m[2], m[2]))
            return ("text", f"yes: {_join(found)}" if found else "not that i know of")

        m = re.fullmatch(rf"how many ({MANY}) (?:does|do) (.+?) have", flat)
        if m and _is_actor(m[2].split()):
            found = _lookup(table, m[2], PLURAL[m[1]])
            return ("text", f"i know of {len(found)}: {_join(found)}" if found
                    else "i do not know of any")

        m = re.fullmatch(r"why (?:is (.+) dead|did (.+) die)", flat)
        if m and _is_actor((m[1] or m[2]).split()):
            victim = m[1] or m[2]
            obj = {"i": "me", "he": "him", "she": "her"}.get(victim, victim)
            killers = table.ask(code(f"who killed {obj}"))
            if not killers:
                return ("text", "i do not know why")
            shown = term_text(_shown(victim), object_form=True)
            shown = {"i": "me"}.get(shown, shown)
            return ("text", f"{_join(killers)} killed {shown}")

        m = re.fullmatch(r"(?:tell me everything about|what else do you know about) (.+)", flat)
        if m and _is_actor(m[1].split()):
            tree = code(f"what do you know about {m[1]}")
            found = table.ask(tree) or []
            name = _shown(m[1]).name
            kept = [s[len("i know that "):] for s in found if name in s.split()[3:]
                    or f"{name}'s" in s.split()[3:]]
            return ("text", "; ".join(kept) if kept else "nothing that i know of")

        # two questions in one, or one question about several people
        m = re.fullmatch(r"((?:is|am|are|was|did|does|do) .+?) (?:and|, and) ((?:is|am|are|was|did|does|do) .+)", flat)
        if m:
            trees = [code(part, ask=table.question) for part in m.groups()]
            if all(t is not None and is_question(t) for t in trees):
                return ("value", _all([yes_no(table, t) for t in trees]))
        m = (re.fullmatch(rf"(are|were) (?:both )?(.+?) ((?:my|your|\S+'s) (?:{MANY}))", text)
             or re.fullmatch(rf"(are|were) (?:both )?(.+?) ({'|'.join(ADJECTIVE_OF.values())}|boys|girls|{'|'.join(KIND_PLURALS)}|sisters|brothers|friends|cousins|neighbors|classmates|colleagues|enemies)", text))
        if m and _names(m[2]):
            parts = expand(f"{m[2]} are {m[3]}")
        else:
            m = re.fullmatch(rf"(?:did|does|do) (.+?) (kill|love|hate|see) (.+)", text)
            parts = m and expand(f"{m[1]} {m[2]}{'s' if _is_actor(m[1].split()) else ''} {m[3]}")
        if parts:
            trees = [code(p, ask=table.question) for p in parts]
            return ("value", _all([yes_no(table, as_question(t)) for t in trees]))
    except NeedGender as e:
        return ("text", str(e))
    except (ValueError, TypeError, AttributeError, IndexError):
        return None
    return None


def split_message(text):
    """"mary is dead. is she alive?" -> the sentences, keeping any "?"."""
    return [s.strip() for s in re.findall(r"[^.!?;]+\??", text) if s.strip(" ?")]
