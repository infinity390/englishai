from .base import *
import itertools
import copy
import re


def combine_relation(node):
    node.children = [
        combine_relation(c)
        for c in node.children
    ]
    if node.name != "friend":
        return node
    if len(node.children) != 1:
        return node
    child = node.children[0]
    if child.name not in ["boy", "girl"]:
        return node
    if len(child.children) != 1:
        return node
    return TreeNode(
        child.name + "-friend",
        child.children
    )


def parse_noun_phrase(words):
    if not words:
        return None, None
    vocabulary = {
        "i", "you", "he", "she",
        "it", "we", "they",
        "my", "your", "his",
        "her", "our", "their",
        "myself", "yourself", "herself", "himself", "themselves", "ourselves",
        "father", "mother", "mom", "dad", "papa", "mama",
        "brother", "sister",
        "son", "daughter",
        "friend", "spouse", "husband", "wife", "grandfather", "grandmother", "grandson", "granddaughter", "uncle", "aunt", "nephew", "niece", "cousin",
        "teacher", "student", "boss", "employee", "doctor", "patient", "neighbor", "classmate", "colleague", "enemy",
        "boy",
        "girl",
        "me",
        "him",
        "them",
        "us",
        "men",
        "women",
        "children",
        "people",
        "mice",
        "geese",
        "teeth",
        "feet"
    }
    names = NAMES | {"x", "y", "z", "w"}
    pronoun_map = {
        "your": "you",
        "my": "i",
        "his": "he",
        "her": "she",
        "their": "they",
        "our": "we",
        "me": "i",
        "myself": "i",
        "him": "he",
        "them": "they",
        "us": "we",
        "herself": "she",
        "himself": "he",
    }
    pronoun_number = {
        "i": "singular",
        "you": "plural",
        "he": "singular",
        "she": "singular",
        "it": "singular",
        "we": "plural",
        "they": "plural"
    }
    irregular_plural = {
        "men": "man",
        "women": "woman",
        "children": "child",
        "people": "person",
        "mice": "mouse",
        "geese": "goose",
        "teeth": "tooth",
        "feet": "foot"
    }

    def singularize(w):
        if w in irregular_plural:
            return irregular_plural[w], True
        if w.endswith("ies") and len(w) > 3:
            return w[:-3] + "y", True
        if w.endswith("ses") and len(w) > 3:
            return w[:-2], True
        if w.endswith("s") and not w.endswith("ss") and len(w) > 1:
            return w[:-1], True
        return w, False

    def atom(w):
        if w == "'s":
            return None, None
        if w.endswith("'s"):
            w = w[:-2]
        w = w.lower()
        raw = w
        if raw in names:
            return raw, "singular"
        singular_candidate, _ = singularize(raw)
        if (
            raw not in vocabulary
            and singular_candidate not in vocabulary
        ):
            raise ValueError(
                f"Invalid vocabulary word: {raw}"
            )
        w = pronoun_map.get(w, w)
        if w in pronoun_number:
            return (
                w,
                pronoun_number[w]
            )
        singular, is_plural = singularize(w)
        return (
            singular,
            "plural" if is_plural else "singular"
        )

    clean = []
    numbers = []
    for w in words:
        atom_word, number = atom(w)
        if atom_word is not None:
            clean.append(atom_word)
            numbers.append(number)
    if not clean:
        return None, None
    node = TreeNode(clean[0])
    for w in clean[1:]:
        node = node.fx(w)
    head_number = numbers[-1]
    return node, head_number


def has_branch(node, name):
    if node is None:
        return False
    if node.name in name and node.children != []:
        return True
    for child in node.children:
        if has_branch(child, name):
            return True
    return False


CUSTOM_WORDS = set()      # describing words the user has defined


def parse_adjective(words):
    if not words:
        raise ValueError("Invalid adjective: <empty>")
    word = words[0]
    vocabulary = {
        "happy": "happy",
        "sad": "sad",
        "awake": "awake", "asleep": "asleep", "rich": "rich", "poor": "poor", "tall": "tall", "short": "short", "young": "young", "old": "old", "sick": "sick", "healthy": "healthy", "strong": "strong", "weak": "weak", "angry": "angry", "calm": "calm",
        "hungry": "hungry", "full": "full", "busy": "busy", "free": "free", "tired": "tired", "rested": "rested", "guilty": "guilty", "innocent": "innocent", "clean": "clean", "dirty": "dirty",
        "excited": "excited", "bored": "bored", "proud": "proud", "ashamed": "ashamed", "hopeful": "hopeful", "hopeless": "hopeless", "relaxed": "relaxed", "nervous": "nervous", "confident": "confident", "shy": "shy", "kind": "kind", "cruel": "cruel", "brave": "brave", "cowardly": "cowardly", "smart": "smart", "foolish": "foolish", "lazy": "lazy", "hardworking": "hardworking", "polite": "polite", "rude": "rude", "generous": "generous", "greedy": "greedy", "quiet": "quiet", "loud": "loud", "careful": "careful", "careless": "careless", "fast": "fast", "slow": "slow", "heavy": "heavy", "light": "light", "wet": "wet", "dry": "dry", "lonely": "lonely", "surprised": "surprised", "curious": "curious", "jealous": "jealous", "thirsty": "thirsty", "injured": "injured", "infected": "infected", "feverish": "feverish",
        **{w: w for w in ("lucky", "unlucky", "famous", "safe", "popular", "helpful",
                          "trusted", "important")},
        "alive": "live",
        "dead": "die"
    }
    w = word.lower()
    if w in CUSTOM_WORDS and len(words) == 1:
        return w
    if w not in vocabulary.keys() or len(words) != 1:
        raise ValueError(
            f"Invalid adjective: {word}"
        )
    return vocabulary[w]


def actor(words):
    node, number = parse_noun_phrase(words)
    node = combine_relation(node)
    if has_branch(node, ["you", "we", "they", "i", "she", "he"]):
        raise ValueError(f"Pronoun is branch node")
    root = copy.deepcopy(node)
    root2 = copy.deepcopy(node)
    while root2.children:
        root2 = root2.children[0]
    if root.children != [] and root2.name in ["you", "we", "they", "i", "she", "he"] and root2.name == words[0]:
        raise ValueError(f"Pronoun has a wrong form")
    if root.name == "i":
        person = ["1st"]
    elif root.name == "you":
        person = ["2nd"]
    elif root.name in ["he", "she", "it"]:
        person = ["3rd"]
    elif root.name == "we":
        person = ["1st"]
    elif root.name == "they":
        person = ["3rd"]
    else:
        person = ["3rd"]
    original = words[0].lower()
    subject_forms = {
        "i",
        "he",
        "she",
        "we",
        "they"
    }
    object_forms = {
        "me",
        "him",
        "her",
        "us",
        "them"
    }
    either_forms = {
        "you",
        "it"
    }
    if original in subject_forms:
        form = "subject"
    elif original in object_forms:
        form = "object"
    elif original in either_forms:
        form = "either"
    else:
        form = "either"
    return {
        "tree": node,
        "number": [number],
        "person": person,
        "form": form
    }


def aux_verb(word_list):
    if not word_list:
        return None
    w = " ".join(word_list).lower().strip()
    if w == "is":
        return {
            "tense": "present",
            "person": ["3rd"],
            "number": "singular"
        }
    if w == "am":
        return {
            "tense": "present",
            "person": ["1st"],
            "number": "singular"
        }
    if w == "are":
        return {
            "tense": "present",
            "person": ["2nd", "3rd"],
            "number": "plural"
        }
    if w == "was":
        return {
            "tense": "past",
            "person": ["1st", "3rd"],
            "number": "singular"
        }
    if w == "were":
        return {
            "tense": "past",
            "person": ["1st", "2nd", "3rd"],
            "number": "plural"
        }
    if w == "will":
        return {
            "tense": "future",
            "person": ["1st", "2nd", "3rd"]
        }
    raise ValueError(
        f"Invalid verb vocabulary: {w}"
    )


class Speech:
    def __init__(self):
        self.pronoun_map = {}
        self.sentence = []

    def listen_word(self, word):
        pass


# ---------------------------------------------------------------------------
# verbs
# ---------------------------------------------------------------------------
VERB_VOCAB = {
    "eat", "go", "see", "give",
    "take", "run", "die",
    "come", "do", "have",
    "walk", "study", "kill", "want",
    "love", "hate", "help",
    "like", "marry", "meet", "hit", "hope", "fear", "met",
    "tell", "say", "know", "knew", "known", "think", "thought",
    "ate", "went", "gone", "told", "tells",
    "saw", "seen",
    "gave", "given",
    "took", "taken",
    "ran", "died",
    "came",
    "did", "done",
    "had",
    "has",
    "does",
    "teach", "taught", "employ", "treat", "trust"
}

VERB_IRREGULAR = {
    "ate": ("eat", "past"),
    "met": ("meet", "past"),
    "taught": ("teach", "past"),
    "went": ("go", "past"),
    "gone": ("go", "past"),
    "saw": ("see", "past"),
    "seen": ("see", "past"),
    "gave": ("give", "past"),
    "given": ("give", "past"),
    "took": ("take", "past"),
    "taken": ("take", "past"),
    "ran": ("run", "past"),
    "told": ("tell", "past"),
    "said": ("say", "past"),
    "knew": ("know", "past"),
    "known": ("know", "past"),
    "thought": ("think", "past"),
    "tells": ("tell", "present", ["3rd"], "singular"),
    "says": ("say", "present", ["3rd"], "singular"),
    "died": ("die", "past"),
    "dies": ("die", "present", ["3rd"], "singular"),
    "came": ("come", "past"),
    "did": ("do", "past"),
    "done": ("do", "past"),
    "had": ("have", "past"),
    "has": ("have", "present", ["3rd"], "singular"),
    "does": ("do", "present", ["3rd"], "singular"),
}


def _first_known(candidates):
    for c in candidates:
        if c and c in VERB_VOCAB:
            return c
    return None


def _doubled(stem):
    if len(stem) >= 2 and stem[-1] == stem[-2]:
        return stem[:-1]
    return None


def _root_ing(stem):
    if stem in ("dy", "ly"):
        return _first_known([stem[:-1] + "ie"])
    return _first_known([stem, stem + "e", _doubled(stem)])


def _root_ed(stem):
    return _first_known([
        stem,
        stem + "e",
        _doubled(stem),
        stem[:-1] + "y" if stem.endswith("i") else None,
    ])


def _root_s(verb):
    return _first_known([
        verb[:-3] + "y" if verb.endswith("ies") else None,
        verb[:-2],
        verb[:-1],
    ])


def parse_verb(words):
    if not words:
        return None
    if len(words) != 1:
        raise ValueError(
            f"Verb parser accepts exactly one word: {words}"
        )
    verb = words[0].lower()

    def result(root, tense, person=None, number=None, continuous=False):
        return {
            "root": root,
            "tense": tense,
            "person": person or ["1st", "2nd", "3rd"],
            "number": number or ["plural", "singular"],
            "continuous": continuous
        }

    if verb in VERB_IRREGULAR:
        data = VERB_IRREGULAR[verb]
        if len(data) == 2:
            return result(*data)
        root, tense, person, number = data
        return result(root, tense, person, [number])

    if verb in VERB_VOCAB:
        return result(verb, "present")

    if verb.endswith("ing") and len(verb) > 4:
        root = _root_ing(verb[:-3])
        if root:
            return result(root, "present", continuous=True)

    if verb.endswith("ed") and len(verb) > 3:
        root = _root_ed(verb[:-2])
        if root:
            return result(root, "past")

    if verb.endswith("s") and not verb.endswith("ss"):
        root = _root_s(verb)
        if root:
            return result(root, "present", ["3rd"], ["singular"])

    raise ValueError(
        f"Invalid verb vocabulary: {verb}"
    )


ATTITUDE_VERBS = {"know", "think", "want", "say", "hope", "fear"}
THAT_VERBS = {"know", "think", "say", "hope", "fear"}
WANT_VERBS = {"want"}
DO_AUX = ("do", "does", "did")
PRONOUNS = ["she", "he", "i", "we", "they", "you"]
VALID_NOUNS = {
    "boy", "girl", "father", "mother", "friend"
}


VALID_NOUNS |= {"animal", "plant", "organism", "mammal", "bird", "fish", "reptile", "amphibian", "insect", "dog", "cat", "cow", "horse", "lion", "tiger", "elephant", "monkey", "whale", "rabbit", "goat", "sheep", "deer", "wolf", "person", "parrot", "eagle", "crow", "peacock", "penguin", "owl", "sparrow", "duck", "shark", "salmon", "tuna", "sardine", "snake", "lizard", "turtle", "crocodile", "frog", "toad", "salamander", "ant", "bee", "butterfly", "mosquito", "beetle", "tree", "flower", "mango", "banyan", "coconut", "neem", "rose", "lotus", "jasmine", "lily", "farmer", "pilot", "chef", "engineer", "artist", "lawyer", "singer", "writer", "nurse", "driver", "painter", "dancer", "carpenter", "tailor", "scientist", "soldier", "baby", "teenager", "adult", "senior"}


ROLE_NOUNS = {"doctor", "teacher", "student"}
VALID_NOUNS |= ROLE_NOUNS


def validate_noun(word):
    w = word.lower()
    if w in VALID_NOUNS:
        return True
    if w.endswith("s") and w[:-1] in VALID_NOUNS:
        return True
    irregular_plural = {
        "men", "women", "children",
        "people", "mice", "geese",
        "feet", "teeth"
    }
    if w in irregular_plural:
        return True
    return False


NON_NOUN_BLOCKLIST = {
    "is", "are", "am", "was", "were", "be", "been", "being",
    "do", "does", "did",
    "have", "has", "had",
    "will", "would", "shall", "should",
    "can", "could", "may", "might",
    "go", "goes", "went", "gone",
    "eat", "eats", "ate",
    "see", "saw", "seen",
    "kill", "killed", "killing"
}


def parse_category(words):
    if not words:
        return None
    if len(words) > 2 or (len(words) == 2 and words[0].lower() not in ("a", "an")):
        raise ValueError(f"Invalid noun phrase: {' '.join(words)}")
    word = words[-1].lower()
    if word in NON_NOUN_BLOCKLIST:
        raise ValueError(f"Invalid noun (verb detected): {word}")
    if not validate_noun(word):
        raise ValueError(f"Invalid noun: {word}")
    irregular_plural = {
        "men": "man",
        "women": "woman",
        "children": "child",
        "people": "person",
        "mice": "mouse",
        "geese": "goose",
        "feet": "foot",
        "teeth": "tooth"
    }
    if len(words) == 2 and words[0].lower() in ["a", "an"]:
        return {
            "root": word,
            "number": "singular"
        }
    if word in irregular_plural:
        return {
            "root": irregular_plural[word],
            "number": "plural"
        }
    if word.endswith("s") and not word.endswith("ss"):
        return {
            "root": word[:-1],
            "number": "plural"
        }
    return {"root": word, "number": "singular"}


SYNONYMS = {
    "boy": "boy",
    "man": "boy",
    "male": "boy",
    "girl": "girl",
    "woman": "girl",
    "female": "girl",
    "father": "father",
    "dad": "father",
    "papa": "father",
    "mother": "mother",
    "mom": "mother",
    "mama": "mother",
    "friend": "friend",
    "mate": "friend",
    "buddy": "friend",
    "i": "i",
    "me": "i",
    "myself": "i",
    "you": "you",
    "yourself": "you",
    "he": "he",
    "him": "he",
    "she": "she",
    "her": "she",
    "they": "they",
    "them": "they"
}


def normalize_synonyms(node):
    if node is None:
        return None
    node.name = SYNONYMS.get(node.name, node.name)
    node.children = [
        normalize_synonyms(child)
        for child in node.children
    ]
    return node


def split_sentence(words):
    results = []
    n = len(words)

    def valid_given(given, chunk):
        return given == " ".join(chunk)

    def valid_actor(chunk):
        try:
            return actor(chunk) is not None
        except Exception:
            return False

    def valid_adjective(chunk):
        try:
            return parse_adjective(chunk) is not None
        except Exception:
            return False

    def valid_aux(chunk):
        try:
            return aux_verb(chunk) is not None
        except Exception:
            return False

    def valid_noun(chunk):
        try:
            return parse_category(chunk) is not None
        except Exception:
            return False

    def valid_verb(chunk):
        try:
            return parse_verb(chunk) is not None
        except Exception:
            return False

    parsers = [
        ("actor", valid_actor),
        ("aux", valid_aux),
        ("verb", valid_verb),
        ("to", lambda x: valid_given("to", x)),
        ("be", lambda x: valid_given("be", x)),
        ("not", lambda x: valid_given("not", x)),
        ("that", lambda x: valid_given("that", x)),
        ("who", lambda x: valid_given("who", x)),
        ("whom", lambda x: valid_given("whom", x)),
        ("what", lambda x: valid_given("what", x)),
        ("noun", valid_noun),
        ("adjective", valid_adjective),
    ]

    def recurse(index, splits, funcs):
        if index >= n:
            for i in range(len(funcs) - 1):
                if funcs[i] == "actor" and funcs[i + 1] == "actor":
                    if i == 0 or funcs[i - 1] != "aux":
                        return
            results.append((splits[:], funcs[:]))
            return

        for end in range(index + 1, n + 1):
            chunk = words[index:end]
            matched_any = False

            for name, parser in parsers:
                try:
                    if parser(chunk):
                        matched_any = True
                        splits.append(chunk)
                        funcs.append(name)
                        recurse(end, splits, funcs)
                        splits.pop()
                        funcs.pop()
                except Exception:
                    pass

            if not matched_any:
                splits.append(chunk)
                funcs.append("sentence")
                recurse(end, splits, funcs)
                splits.pop()
                funcs.pop()

    recurse(0, [], [])
    return results


def combine_features(split, funcs):
    result = {
        "tense": None,
        "person": None,
        "number": None,
        "continuous": False,
        "valid": True
    }
    person_intersection = None
    number_intersection = None
    for chunk, fn in zip(split, funcs):
        if fn == "actor":
            act = actor(chunk)
            persons = act["person"]
            numbers = act["number"]
            if person_intersection is None:
                person_intersection = set(persons)
            else:
                person_intersection &= set(persons)
            if number_intersection is None:
                number_intersection = set(numbers)
            else:
                number_intersection &= set(numbers)
        elif fn == "aux":
            aux = aux_verb(chunk)
            if aux is None:
                continue
            persons = aux.get(
                "person",
                ["1st", "2nd", "3rd"]
            )
            numbers = []
            if "number" in aux:
                numbers = [aux["number"]]
            if aux.get("tense") is not None:
                result["tense"] = aux["tense"]
            if person_intersection is None:
                person_intersection = set(persons)
            else:
                person_intersection &= set(persons)
            if numbers:
                if number_intersection is None:
                    number_intersection = set(numbers)
                else:
                    number_intersection &= set(numbers)
        elif fn == "verb":
            verb = parse_verb(chunk)
            persons = verb["person"]
            numbers = verb["number"]
            if result["tense"] is None:
                result["tense"] = verb["tense"]
            result["continuous"] = verb["continuous"]
            if person_intersection is None:
                person_intersection = set(persons)
            else:
                person_intersection &= set(persons)
            if number_intersection is None:
                number_intersection = set(numbers)
            else:
                number_intersection &= set(numbers)
    if (
        person_intersection is not None
        and len(person_intersection) == 0
    ):
        result["valid"] = False
    if (
        number_intersection is not None
        and len(number_intersection) == 0
    ):
        result["valid"] = False
    result["person"] = (
        sorted(list(person_intersection))
        if person_intersection is not None
        else []
    )
    result["number"] = (
        sorted(list(number_intersection))
        if number_intersection is not None
        else []
    )
    return result


def _bad_reflexive(subject_tree, obj_tree, word):
    if obj_tree == subject_tree and obj_tree.name in PRONOUNS:
        return len(word) <= 4 or word[-4:] != "self"
    return False


def _infinitive(subject, split, funcs):
    if funcs == ["verb"]:
        root = parse_verb(split[0])["root"]
        if root in ("kill",):
            return None
        return TreeNode(root, [subject])
    if funcs == ["verb", "actor"]:
        root = parse_verb(split[0])["root"]
        obj = actor(split[1])
        if obj["form"] == "subject":
            return None
        if _bad_reflexive(subject, obj["tree"], split[1][0].lower()):
            return None
        return TreeNode(root, [subject, obj["tree"]])
    if funcs == ["be", "adjective"]:
        return subject.fx(parse_adjective(split[1]))
    if funcs == ["be", "noun"]:
        return subject.fx(parse_category(split[1])["root"])
    return None


def parse_want(split, funcs):
    i = 0
    question = False
    if funcs[:1] == ["verb"] and split[0][0].lower() in DO_AUX:
        question = True
        i = 1
    if len(funcs) < i + 3 or funcs[i] != "actor" or funcs[i + 1] != "verb":
        return None
    want_verb = parse_verb(split[i + 1])
    if want_verb["root"] not in WANT_VERBS:
        return None
    if question and split[i + 1][0].lower() not in WANT_VERBS:
        return None
    wanter = actor(split[i])
    if wanter["form"] == "object":
        return None
    j = i + 2
    if funcs[j] == "actor":
        who = actor(split[j])
        if who["form"] == "subject":
            return None
        subject = who["tree"]
        j += 1
    else:
        subject = wanter["tree"]
    if j >= len(funcs) or funcs[j] != "to":
        return None
    content = _infinitive(subject, split[j + 1:], funcs[j + 1:])
    if content is None:
        return None
    out = TreeNode("want", [wanter["tree"], content])
    return out.fx("question") if question else out


PLACEHOLDERS = ["lucy", "sarah", "emma", "david", "james", "michael"]


def _has_node(tree, name):
    return tree.name == name or any(_has_node(c, name) for c in tree.children)


def _is_actor(words):
    try:
        return bool(words) and actor(words) is not None
    except Exception:
        return False


def parse_wh(words):
    lower = [w.lower() for w in words]
    if len(lower) < 2 or lower[0] not in ("who", "whom", "what"):
        return None
    rest, rest_l = words[1:], lower[1:]
    if lower[0] == "what":
        if len(rest) >= 3 and rest_l[0] in DO_AUX:
            try:
                root = parse_verb([rest_l[-1]])["root"]
                if root not in ATTITUDE_VERBS:
                    return None
                holder = actor(rest[1:-1])["tree"]
            except ValueError:
                return None
            return normalize_synonyms(
                TreeNode("query", [TreeNode(root, [holder, TreeNode("what")])])
            )
        return None
    if rest_l[0] in DO_AUX:
        statement = rest[1:]
        if not statement:
            return None
        placeholder = next((p for p in PLACEHOLDERS if p not in lower), None)
        statement = statement + [placeholder]
    elif rest_l[0] in ("is", "are", "was", "were") and _is_actor(rest[1:]):
        return None
    else:
        placeholder = next((p for p in PLACEHOLDERS if p not in lower), None)
        statement = [placeholder] + rest
    try:
        inner = code(" ".join(statement))
    except ValueError:
        return None
    if inner is None:
        return None
    inner = replace(inner, TreeNode(placeholder), TreeNode("who"))
    if not _has_node(inner, "who"):
        return None
    return TreeNode("query", [inner])


POSSESSIVE = {"i": "my", "you": "your", "he": "his", "she": "her",
              "it": "its", "we": "our", "they": "their"}
ADJECTIVE_OF = {**{w: w for w in ("lucky", "unlucky", "famous", "safe", "popular", "helpful", "trusted", "important")},
                "die": "dead", "live": "alive", "happy": "happy", "sad": "sad",
                "awake": "awake", "asleep": "asleep", "rich": "rich", "poor": "poor", "tall": "tall", "short": "short", "young": "young", "old": "old", "sick": "sick", "healthy": "healthy", "strong": "strong", "weak": "weak", "angry": "angry", "calm": "calm",
                "hungry": "hungry", "full": "full", "busy": "busy", "free": "free", "tired": "tired", "rested": "rested", "guilty": "guilty", "innocent": "innocent", "clean": "clean", "dirty": "dirty",
                "excited": "excited", "bored": "bored", "proud": "proud", "ashamed": "ashamed", "hopeful": "hopeful", "hopeless": "hopeless", "relaxed": "relaxed", "nervous": "nervous", "confident": "confident", "shy": "shy", "kind": "kind", "cruel": "cruel", "brave": "brave", "cowardly": "cowardly", "smart": "smart", "foolish": "foolish", "lazy": "lazy", "hardworking": "hardworking", "polite": "polite", "rude": "rude", "generous": "generous", "greedy": "greedy", "quiet": "quiet", "loud": "loud", "careful": "careful", "careless": "careless", "fast": "fast", "slow": "slow", "heavy": "heavy", "light": "light", "wet": "wet", "dry": "dry", "lonely": "lonely", "surprised": "surprised", "curious": "curious", "jealous": "jealous", "thirsty": "thirsty", "injured": "injured", "infected": "infected", "feverish": "feverish"}
VERB_PAST = {"kill": "killed", "eat": "ate", "give": "gave", "take": "took",
             "go": "went", "tell": "told", "say": "said", "come": "came",
             "run": "ran", "walk": "walked", "marry": "married", "meet": "met", "teach": "taught", "see": "saw", "help": "helped"}
OBJECT_PRONOUNS = {"i": "me", "he": "him", "she": "her", "we": "us", "they": "them"}


def term_text(t, object_form=False):
    if not t.children:
        name = t.name
        if object_form and name in OBJECT_PRONOUNS:
            return OBJECT_PRONOUNS[name]
        return name
    owner = t.children[0]
    if not owner.children and owner.name in POSSESSIVE:
        own = POSSESSIVE[owner.name]
    else:
        own = term_text(owner) + "'s"
    return f"{own} {t.name}"


def _plural(t):
    return not t.children and t.name in ("you", "we", "they")


def _be(t):
    if not t.children and t.name == "i":
        return "am"
    return "are" if _plural(t) else "is"


def _present(root, t):
    if (not t.children and t.name in ("i",)) or _plural(t):
        return root
    if root.endswith(("s", "sh", "ch", "x", "o")):
        return root + "es"
    if root.endswith("y") and root[-2:-1] not in "aeiou":
        return root[:-1] + "ies"
    return root + "s"


def _article(word):
    return ("an " if word[0] in "aeiou" else "a ") + word


def _predicate(pred, t):
    if pred in ADJECTIVE_OF:
        return f"{_be(t)} {ADJECTIVE_OF[pred]}"
    return f"{_be(t)} {_article(pred)}"


def say_fact(fact):
    kind = fact[0]
    if kind == "equal":
        return f"{term_text(fact[1])} {_be(fact[1])} {term_text(fact[2])}"
    if kind == "link":
        _, rel, owner, target = fact
        return f"{term_text(target)} {_be(target)} {term_text(TreeNode(rel, [owner]))}"
    if kind == "unary":
        return f"{term_text(fact[2])} {_predicate(fact[1], fact[2])}"
    _, rel, a, b = fact
    if rel in COMPARATIVES:
        return f"{term_text(a)} {_be(a)} {phrase(rel)} {term_text(b, object_form=True)}"
    verb = VERB_PAST.get(rel) or _present(rel, a)
    return f"{term_text(a)} {verb} {term_text(b, object_form=True)}"


def _to_clause(fact, holder):
    kind = fact[0]
    if kind == "unary":
        subject, rest = fact[2], "be " + (
            ADJECTIVE_OF.get(fact[1]) or _article(fact[1]))
    elif kind == "binary":
        subject, rest = fact[2], f"{fact[1]} {term_text(fact[3], object_form=True)}"
    elif kind == "link":
        subject = fact[3]
        rest = f"be {term_text(TreeNode(fact[1], [fact[2]]))}"
    else:
        subject, rest = fact[1], f"be {term_text(fact[2])}"
    if subject == holder:
        return f"to {rest}"
    return f"{term_text(subject, object_form=True)} to {rest}"


def say_attitude(att, holder, fact):
    h = f"{term_text(holder)} {_present(att, holder)}"
    if att == "want":
        return f"{h} {_to_clause(fact, holder)}"
    return f"{h} that {say_fact(fact)}"


def infer_equation2(split, funcs):
    if funcs == ["actor", "verb", "actor", "that", "sentence"]:
        a = actor(split[0])["tree"]
        a2 = actor(split[2])["tree"]
        eq = code(" ".join(split[4:][0]))
        if split[1][0] in "tell told tells said says say".split(" "):
            return TreeNode("convey", [a, a2, eq])
    if split[0] != ["who"] and combine_features(split[:2], funcs[:2])["valid"] is False:
        return None
    last_actor = None
    if funcs == ["actor", "verb", "that", "sentence"]:
        root = parse_verb(split[1])["root"]
        if root in THAT_VERBS:
            try:
                inner = code(" ".join(split[3]))
            except ValueError:
                return None
            if inner is None:
                return None
            return TreeNode(root, [actor(split[0])["tree"], inner])
    if (
        funcs == ["verb", "actor", "verb", "that", "sentence"]
        and split[0][0].lower() in DO_AUX
    ):
        root = parse_verb(split[2])["root"]
        if root in THAT_VERBS:
            try:
                inner = code(" ".join(split[4]))
            except ValueError:
                return None
            if inner is None:
                return None
            return TreeNode(root, [actor(split[1])["tree"], inner]).fx("question")
    if funcs == ["aux", "actor", "actor"]:
        a1 = actor(split[1])["tree"]
        a2 = actor(split[2])["tree"]
        return TreeNode("equal", [a1, a2]).fx("question")
    if funcs.count("actor") == 2:
        if len(split) >= 3 and funcs[-1] == "actor" and actor(split[-1])["form"] == "subject":
            return None
        lst = []
        for i in range(len(funcs)):
            if funcs[i] == "actor":
                lst.append(i)
        ga = gender(actor(split[lst[0]])["tree"])
        last_actor = actor(split[lst[1]])
        if ga == "male":
            last_actor["tree"] = replace(last_actor["tree"], TreeNode("he"), actor(split[lst[0]])["tree"])
        elif ga == "female":
            last_actor["tree"] = replace(last_actor["tree"], TreeNode("she"), actor(split[lst[0]])["tree"])
        if actor(split[lst[0]])["tree"] == actor(split[lst[1]])["tree"] and last_actor["tree"].name in ["she", "he", "i", "we", "they", "you"]:
            if len(split[lst[1]][0]) <= 4 or split[lst[1]][0][-4:] != "self":
                return None
    want = parse_want(split, funcs)
    if want is not None:
        return want
    if funcs == ["who", "aux", "actor"]:
        a = actor(split[2])["tree"]
        return a.fx("who")
    if funcs == ["actor", "aux", "adjective"]:
        return actor(split[0])["tree"].fx(parse_adjective(split[2]))
    if funcs == ["actor", "aux", "not", "adjective"]:
        return actor(split[0])["tree"].fx(parse_adjective(split[3])).fx("not")
    if funcs == ["actor", "aux", "noun"]:
        return actor(split[0])["tree"].fx(parse_category(split[2])["root"])
    if funcs == ["aux", "actor", "noun"]:
        a = actor(split[1])["tree"]
        v = parse_category(split[2])["root"]
        return TreeNode(v, [a]).fx("question")
    if funcs == ["aux", "actor", "adjective"]:
        a = actor(split[1])["tree"]
        return a.fx(parse_adjective(split[2])).fx("question")
    if (
        funcs == ["verb", "actor", "verb", "actor"]
        and split[0][0].lower() in DO_AUX
    ):
        a, b = actor(split[1])["tree"], last_actor["tree"]
        return TreeNode(parse_verb(split[2])["root"], [a, b]).fx("question")
    if funcs == ["actor", "aux", "not", "noun"]:
        lst = " ".join(split[0] + split[1] + split[3])
        return code(lst).fx("not")
    if funcs == ["actor", "verb", "to", "verb"]:
        v1 = parse_verb(split[1])["root"]
        if v1 in WANT_VERBS:
            return None
        v2 = parse_verb(split[3])["root"]
        a1 = actor(split[0])["tree"]
        return TreeNode(v1, [a1, a1.fx(v2)])
    if funcs == ["actor", "verb", "to", "verb", "actor"]:
        v1 = parse_verb(split[1])["root"]
        if v1 in WANT_VERBS:
            return None
        v2 = parse_verb(split[3])["root"]
        a1 = actor(split[0])["tree"]
        return TreeNode(v1, [a1, TreeNode(v2, [a1, last_actor["tree"]])])
    if funcs == ["actor", "aux", "verb", "actor"]:
        if parse_verb(split[2])["continuous"] is False:
            return None
        a, b = actor(split[0])["tree"], last_actor["tree"]
        return TreeNode(parse_verb(split[2])["root"], [a, b])
    if funcs == ["actor", "aux", "verb"]:
        out = parse_verb(split[2])["root"]
        if out in ["kill"]:
            return None
        return actor(split[0])["tree"].fx(out)
    if funcs == ["actor", "verb"]:
        return actor(split[0])["tree"].fx(parse_verb(split[1])["root"])
    if funcs == ["actor", "verb", "actor"]:
        return TreeNode(parse_verb(split[1])["root"], [actor(split[0])["tree"], last_actor["tree"]])
    if funcs == ["actor", "aux", "actor"]:
        return TreeNode("equal", [actor(split[0])["tree"], last_actor["tree"]])
    return None


def infer_equation(split, funcs):
    out = infer_equation2(split, funcs)
    return normalize_synonyms(out)


# questions that compare what someone thinks or says with what is true
JUDGEMENTS = {"mistaken": "mistaken", "deluded": "mistaken", "wrong": "mistaken",
              "lying": "lying"}


def parse_judgement(words):
    """is john lying / did john lie / who is deluded / what is john wrong about"""
    lower = [w.lower() for w in words]
    if len(lower) < 3:
        return None
    be = ("is", "am", "are", "was", "were")
    try:
        if lower[0] == "what" and lower[1] in be and lower[-1] == "about" and lower[-2] in JUDGEMENTS:
            who = actor(words[2:-2])["tree"]
            return TreeNode("query", [TreeNode(JUDGEMENTS[lower[-2]], [who, TreeNode("what")])])
        if lower[-1] in JUDGEMENTS and lower[0] in be:
            return TreeNode(JUDGEMENTS[lower[-1]], [actor(words[1:-1])["tree"]]).fx("question")
        if lower[0] == "who" and lower[1] in be and len(lower) == 3 and lower[2] in JUDGEMENTS:
            return TreeNode("query", [TreeNode(JUDGEMENTS[lower[2]], [TreeNode("who")])])
        if lower[0] in DO_AUX and lower[-1] == "lie":
            return TreeNode("lying", [actor(words[1:-1])["tree"]]).fx("question")
    except (ValueError, TypeError):
        return None
    return None


# comparative -> its opposite
COMPARATIVES = {"taller": "shorter", "shorter": "taller", "older": "younger",
                "younger": "older", "richer": "poorer", "poorer": "richer",
                "stronger": "weaker", "weaker": "stronger", "bigger than": "smaller than", "smaller than": "bigger than", "faster than": "slower than", "slower than": "faster than", "heavier than": "lighter than", "lighter than": "heavier than", "smarter than": "dumber than", "dumber than": "smarter than", "north of": "south of", "south of": "north of", "east of": "west of", "west of": "east of", "above": "below", "below": "above", "senior to": "junior to", "junior to": "senior to"}


def phrase(word):
    """"taller" -> "taller than"; "north of" is already whole."""
    return word if " " in word or word in ("above", "below") else word + " than"


def parse_comparison(words):
    """a is taller than b / is a taller than b / who is taller than b"""
    text = " ".join(words).lower()
    words_re = "|".join(phrase(w) for w in COMPARATIVES)
    be = r"(?:is|am|are|was|were)"
    question = re.fullmatch(rf"{be}( not)? (.+?) ({words_re}) (.+)", text)
    statement = re.fullmatch(rf"(.+?) {be}( not)? ({words_re}) (.+)", text)
    if question:
        neg, left, word, right = question.groups()
    elif statement:
        left, neg, word, right = statement.groups()
    else:
        return None
    word = word.removesuffix(" than")
    right = AS_SUBJECT.get(right, right)
    if not _np(right) or not (left == "who" or _np(left)):
        return None
    a = TreeNode("who") if left == "who" else actor(left.split())["tree"]
    tree = normalize_synonyms(TreeNode(word, [a, actor(right.split())["tree"]]))
    if left == "who":
        return TreeNode("query", [tree])
    if question:
        tree = tree.fx("question")
    return TreeNode("not", [tree]) if neg else tree


def parse_core(sentence):
    """The original grammar.  code() rewrites other phrasings into what this reads."""
    words = sentence.split()
    lower = [w.lower() for w in words]
    judgement = parse_judgement(words)
    if judgement is not None:
        return judgement
    comparison = parse_comparison(words)
    if comparison is not None:
        return comparison
    wh = parse_wh(words)
    if wh is not None:
        return wh
    limit = lower.index("that") if "that" in lower else len(words)
    if "not" in lower[:limit]:
        neg_index = lower.index("not")
        start = neg_index
        # "john does not kill mary" -> "john kill mary": drop the helper verb too
        if neg_index > 1 and lower[neg_index - 1] in DO_AUX:
            start = neg_index - 1
        sub_words = words[:start] + words[neg_index + 1:]
        sub_code = code(" ".join(sub_words))
        if sub_code is not None:
            return TreeNode("not", [sub_code])

    out = split_sentence(words)
    if len(out) == 0:
        return None
    else:
        for out2 in out:
            out3 = infer_equation(*out2)
            if out3 is not None:
                return out3
    return actor(words)["tree"]


# ---------------------------------------------------------------------------
# phrasing front-end
#
# Everything below turns other ways of saying something into sentences, or
# directly into the trees, that the grammar above already produces.  It adds no
# new node names.  Order: normalize words, unwrap questions, rewrite phrases,
# then parse.
# ---------------------------------------------------------------------------
CONTRACTIONS = {
    "i'm": "i am", "im": "i am", "you're": "you are", "youre": "you are",
    "he's": "he is", "she's": "she is", "who's": "who is", "whos": "who is",
    "what's": "what is", "whats": "what is", "that's": "that is",
    "it's": "it is", "isn't": "is not", "isnt": "is not",
    "aren't": "are not", "arent": "are not", "wasn't": "was not",
    "wasnt": "was not", "weren't": "were not", "werent": "were not",
    "don't": "do not", "dont": "do not", "doesn't": "does not",
    "doesnt": "does not", "didn't": "did not", "didnt": "did not",
    "hasn't": "has not", "hasnt": "has not", "haven't": "have not",
    "havent": "have not", "u": "you", "r": "are"}

# one word for one word
WORDS = {
    # family
    "dad": "father", "daddy": "father", "papa": "father", "pop": "father",
    "mom": "mother", "mum": "mother", "mommy": "mother", "mummy": "mother",
    "mama": "mother", "ma": "mother", "bro": "brother", "sis": "sister",
    "kid": "child", "grandpa": "grandfather", "granddad": "grandfather",
    "grandad": "grandfather", "grandma": "grandmother", "granny": "grandmother",
    "nana": "grandmother", "auntie": "aunt", "aunty": "aunt", "hubby": "husband",
    "pal": "friend", "buddy": "friend", "mate": "friend", "bestie": "friend",
    # roles
    "neighbour": "neighbor", "coworker": "colleague", "pupil": "student",
    "foe": "enemy",
    # more adjectives
    "starving": "hungry", "exhausted": "tired",
    "sleeping": "asleep", "wealthy": "rich", "ill": "sick", "unwell": "sick",
    "glad": "happy", "unhappy": "sad", "mad": "angry",
    # more verbs
    "adore": "love", "adores": "loves", "adored": "loved", "detest": "hate",
    "detests": "hates", "detested": "hated", "wed": "marry", "weds": "marries",
    "wedded": "married",
    # people
    "man": "boy", "guy": "boy", "dude": "boy", "lad": "boy",
    "woman": "girl", "lady": "girl", "gal": "girl",
    # kill
    "murder": "kill", "murders": "kills", "murdered": "killed",
    "murdering": "killing", "slay": "kill", "slays": "kills", "slew": "killed",
    "slain": "killed", "assassinate": "kill", "assassinates": "kills",
    "assassinated": "killed", "murderer": "killer",
    # think / know / say
    "believe": "think", "believes": "thinks", "believed": "thought",
    "reckon": "think", "reckons": "thinks", "reckoned": "thought",
    "suppose": "think", "supposes": "thinks", "supposed": "thought",
    "assume": "think", "assumes": "thinks", "assumed": "thought",
    "realize": "know", "realizes": "knows", "realized": "knew",
    "realise": "know", "realises": "knows", "realised": "knew",
    "claim": "say", "claims": "says", "claimed": "said",
    "state": "say", "states": "says", "stated": "said",
    "insist": "say", "insists": "says", "insisted": "said",
    "assert": "say", "asserts": "says", "asserted": "said",
    "declare": "say", "declares": "says", "declared": "said",
    # dead
    "deceased": "dead", "lifeless": "dead", "perish": "die",
    "perishes": "dies", "perished": "died"}


def _want(match):
    """The form of "want" that agrees with the word before."""
    subject, past = match.group(1), match.group("past")
    if past:
        return f"{subject} wanted to"
    plain = subject in ("i", "you", "we", "they")
    return f"{subject} {'want' if plain else 'wants'} to"


def _aint(match):
    subject = match.group(1)
    be = "am" if subject == "i" else "are" if subject in ("you", "we", "they") else "is"
    return f"{subject} {be} not"


PHRASES = [
    (r"^(?:is|are|am|was) (.+) married to (.+)$", r"did \1 marry \2"),
    (r"^(?:is|are|am|was) (\w+) and (\w+) married$", r"is \1 \2's spouse"),
    (r"\b(got|is|are|am) married to\b", "married"),
    (r"\b(\S+) ain'?t\b", _aint),
    (r"\b(\S+)'s (?=(dead|alive|a|an|not|lying|wrong|right|mistaken|male|female)\b)", r"\1 is "),
    (r"\b(\S+)'s (?=(not )?(killed|murdered|loved|hated|seen|helped) by\b)", r"\1 is "),
    (r"\b(please|pls|plz|actually|really|totally|definitely|still|also|just|at all)\b", ""),
    (r"^(so|well|hey|ok|okay) ", ""),
    (r"\bnever\b", "not"),
    (r"\bno longer (alive|living)\b", "not alive"),
    (r"\b(is|am|are) no (boy|girl)\b", r"\1 not a \2"),
    (r"\b(is|am|are)( not)? male$", r"\1\2 a boy"),
    (r"\b(is|am|are)( not)? female$", r"\1\2 a girl"),
    (r"^(is|am|are)( not)? (.+) male$", r"\1\2 \3 a boy"),
    (r"^(is|am|are)( not)? (.+) female$", r"\1\2 \3 a girl"),
    (r"\ba male\b", "a boy"),
    (r"\ba female\b", "a girl"),
    (r"(?<=\S )(living|breathing)$", "alive"),
    (r"\b(passed away|passed on|kicked the bucket)\b", "died"),
    (r"\bpasses (away|on)\b", "dies"),
    (r"\bpass (away|on)\b", "die"),
    (r"\b(\S+) would(?P<past>) (?:like|love) to\b", _want),
    (r"\b(\S+) (?:(?P<past>wished|desired)|wishes|wish|desires|desire) to\b", _want),
    (r"\b(\S+) (?P<past>)wanna\b", _want),
    (r"\b(is|are|am)( not)? (aware|conscious) (?=that\b)", lambda m: (
        "does not know " if m[2] and m[1] == "is" else "do not know " if m[2]
        else "knows " if m[1] == "is" else "know ")),
    (r"\bwas aware (?=that\b)", "knew "),
    (r"\b(?:is|was) (sure|certain|convinced) (?=that\b)", "thinks "),
    (r"\b(?:am|are) (sure|certain|convinced) (?=that\b)", "think "),
]


def normalize(sentence):
    """Lower case, no punctuation, contractions and synonyms written out."""
    text = sentence.lower().replace("\u2019", "'")
    text = re.sub(r'[.?!,;:"]+', " ", text)
    text = " ".join(CONTRACTIONS.get(w, w) for w in text.split())
    for pattern, replacement in PHRASES:
        text = " ".join(re.sub(pattern, replacement, text).split())
    text = " ".join(WORDS.get(w, w) for w in text.split())
    # "has killed" / "had died" mean the same here as "killed" / "died"
    question = re.match(r"(?:has|have|had) (.+ (?:died|lied|killed\b.*|said\b.*))$", text)
    if question:
        return "did " + question[1]
    return re.sub(r"\b(has|have|had) (?=(not )?(died|lied|killed|said)\b)", "", text)


# -- small helpers ----------------------------------------------------------
BE = r"(?:is|am|are|was|were)"
KIN = (r"(?:grandfather|grandmother|grandson|granddaughter|father|mother|brother|"
       r"sister|son|daughter|husband|wife|spouse|uncle|aunt|nephew|niece|cousin|friend|" +
       r"teacher|student|boss|employee|doctor|patient|neighbor|classmate|colleague|enemy)")
GENDERED = {"grandparent": ("grandfather", "grandmother"),
            "grandchild": ("grandson", "granddaughter"), "parent": ("father", "mother"), "child": ("son", "daughter"),
            "sibling": ("brother", "sister")}
OWNER = {"i": "my", "you": "your", "he": "his", "she": "her", "we": "our", "they": "their"}
OWNED = {v: k for k, v in OWNER.items()}
AS_SUBJECT = {"me": "i", "him": "he", "her": "she", "us": "we", "them": "they"}
AS_OBJECT = {v: k for k, v in AS_SUBJECT.items()}
MALE_NAMES, FEMALE_NAMES = {"john", "bob"}, {"mary", "alice"}   # as in rules.txt


class NeedGender(ValueError):
    """"parent", "child" and "sibling" need to know who is a boy or a girl."""


def _np(text):
    return _is_actor(text.split())


def _owner(np):
    """"john" -> "john's", "i" -> "my", "my sister" -> "my sister's"."""
    return OWNER.get(np, np + "'s")


def _bare(possessive):
    """The opposite of _owner, or None."""
    if possessive in OWNED:
        return OWNED[possessive]
    return possessive[:-2] if possessive.endswith("'s") else None


def _is(np):
    return f"{np} {'am' if np == 'i' else 'are' if np in ('you', 'we', 'they') else 'is'}"


def _ask_is(a, b):
    return f"{'am' if a == 'i' else 'are' if a in ('you', 'we', 'they') else 'is'} {a} {b}"


def _gender(np, ask):
    """0 for male, 1 for female, None if unknown."""
    if ask is not None:
        tree = actor(np.split())["tree"]
        for index, noun in enumerate(("boy", "girl")):
            if ask(TreeNode(noun, [tree]).fx("question")) is True:
                return index
    return 0 if np in MALE_NAMES else 1 if np in FEMALE_NAMES else None


def _gendered(a, b, kind, ask):
    """(a, word, b) for "a is b's parent/child/sibling"."""
    sex = _gender(a, ask)
    if sex is not None:
        return a, GENDERED[kind][sex], b
    if kind == "sibling" and _gender(b, ask) is not None:
        return b, GENDERED[kind][_gender(b, ask)], a
    raise NeedGender(f"i need to know if {a} is a boy or a girl")


def _split_pair(text):
    """"my sister lucy's" -> ("my sister", "lucy"): a person, then an owner."""
    words = text.split()
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), words[k:]
        last = _bare(b[-1])
        if last is not None:
            b = " ".join(b[:-1] + [last])
            if _np(a) and _np(b):
                return a, b
    return None


# -- phrase rewrites: each returns a plainer sentence, or None ---------------
PASSIVE = {"killed": "killed", "loved": "loved", "hated": "hated",
           "seen": "saw", "helped": "helped", "liked": "liked",
           "met": "met", "hit": "hit", "taught": "taught",
           "employed": "employs", "treated": "treated", "trusted": "trusts"}
BASE_FORM = {"killed": "kill", "loved": "love", "hated": "hate",
             "seen": "see", "helped": "help", "liked": "like",
             "met": "meet", "hit": "hit", "taught": "teach",
             "employed": "employ", "treated": "treat", "trusted": "trust"}


def _rewrite_of(text):
    """"the father of alice" -> "alice's father", working from the right."""
    words = text.split()
    for i in range(len(words) - 2, 0, -1):
        if words[i] != "of":
            continue
        noun = words[i - 1]
        if not re.fullmatch(rf"{KIN}|grandparent|grandchild|parent|child|sibling|name|killer", noun):
            continue
        start = i - 2 if i >= 2 and words[i - 2] in ("the", "a", "an") else i - 1
        # the longest actor that follows "of"
        for end in range(len(words), i + 1, -1):
            np = " ".join(AS_SUBJECT.get(w, w) if end == i + 2 else w for w in words[i + 1:end])
            if _np(np):
                return " ".join(words[:start] + [_owner(np), noun] + words[end:])
    return None


def _rewrite_passive(text):
    verbs = "|".join(PASSIVE)
    m = re.fullmatch(rf"who {BE} (.+?) (?:{verbs}) by", text) or re.fullmatch(
        rf"by whom {BE} (.+?) (?:{verbs})", text)
    if m and _np(m[1]):
        verb = next(v for v in PASSIVE if v in text.split())
        return f"who {PASSIVE[verb]} {AS_OBJECT.get(m[1], m[1])}"
    m = re.fullmatch(rf"who (?:{BE}|got|has been) ({verbs}) by (.+)", text)
    if m and _np(m[2]):
        return f"who did {AS_SUBJECT.get(m[2], m[2])} {BASE_FORM[m[1]]}"
    question = re.fullmatch(
        rf"(?:{BE}|has|have|had|did)( not)? (.+?)(?: been| being| get)? ({verbs}) by (.+)", text)
    statement = re.fullmatch(
        rf"(.+?) (?:{BE}|got|gets|has been|have been|had been|is being|was being)"
        rf"( not)? ({verbs}) by (.+)", text)
    if question:
        neg, patient, verb, agent = question.groups()
    elif statement:
        patient, neg, verb, agent = statement.groups()
    else:
        return None
    agent = AS_SUBJECT.get(agent, agent)
    if not (_np(patient) and _np(agent)):
        return None
    patient = AS_OBJECT.get(patient, patient)
    if question:
        return f"did {agent}{neg or ''} {BASE_FORM[verb]} {patient}"
    if neg:
        return f"{agent} did not {BASE_FORM[verb]} {patient}"
    return f"{agent} {PASSIVE[verb]} {patient}"


def _rewrite_killer(text):
    m = re.fullmatch(rf"who {BE} (.+) killer", text)
    if m:
        victim = _bare(m[1])
        if victim and _np(victim):
            return f"who killed {AS_OBJECT.get(victim, victim)}"
    m = re.fullmatch(rf"({BE} )?(.+?)(?(1)| {BE}) (?:the )?(\S.*) killer", text)
    if m:
        pair = (m[2], _bare(m[3].split()[-1]))
        victim = " ".join(m[3].split()[:-1] + [pair[1]]) if pair[1] else None
        if victim and _np(m[2]) and _np(victim):
            victim = AS_OBJECT.get(victim, victim)
            return f"did {m[2]} kill {victim}" if m[1] else f"{m[2]} killed {victim}"
    return None


def _rewrite_names(text):
    m = re.fullmatch(r"what is (.+) name", text)
    if m:
        np = _bare(m[1].split()[-1])
        np = " ".join(m[1].split()[:-1] + [np]) if np else None
        if np and _np(np):
            return f"who is {np}"
    m = re.fullmatch(rf"(.+?) name {BE} (\S+)", text)
    if m:
        words = m[1].split()
        last = _bare(words[-1])
        if last and _np(" ".join(words[:-1] + [last])):
            return f"{_is(' '.join(words[:-1] + [last]))} {m[2]}"
    m = re.fullmatch(r"(.+ (?:is|am|are)) (?:called|named) (\S+)", text)
    if m:
        return f"{m[1]} {m[2]}"
    return None


def _rewrite_family(text, ask):
    noun = rf"({KIN}|grandparent|grandchild|parent|child|sibling)"
    m = re.fullmatch(rf"(?:(does|do) )?(.+?) (?(1)have|(?:has|have)) (?:a|an) {noun} (?:named|called) (\S+)", text)
    if m and _np(m[2]) and _np(m[4]):
        aux, np, rel, name = m.groups()
        rest = f"{_owner(np)} {rel}"
        return _ask_is(name, rest) if aux else f"{_is(name)} {rest}"
    m = re.fullmatch(rf"(.+? {BE}(?: not)?) (?:one of (.+ {KIN})s|{noun} to (.+))", text)
    if m:
        if m[2]:
            return f"{m[1]} {m[2]}"
        if _np(m[4]):
            return f"{m[1]} {_owner(AS_SUBJECT.get(m[4], m[4]))} {m[3]}"
    # siblings
    m = re.fullmatch(r"(are )?(.+?) and (.+?)(?(1)| are)( not)? siblings", text)
    if m and _np(m[2]) and _np(AS_SUBJECT.get(m[3], m[3])):
        a, word, b = _gendered(m[2], AS_SUBJECT.get(m[3], m[3]), "sibling", ask)
        if m[1]:
            return _ask_is(a, f"{'not ' if m[4] else ''}{_owner(b)} {word}")
        return f"{_is(a)} {'not ' if m[4] else ''}{_owner(b)} {word}"
    # "a is b's parent / child / sibling", as a statement or a question
    m = re.fullmatch(r"(.+) (grandparent|grandchild|parent|child|sibling)", text)
    if m:
        body, kind = m[1].split(), m[2]
        question = body[0] in ("is", "am", "are")
        if question:
            body = body[1:]
        negated = "not" in body
        body = [w for w in body if w != "not"]
        if not question:
            body = [w for w in body if w not in ("is", "am", "are")]
        pair = _split_pair(" ".join(body))
        if pair:
            a, word, b = _gendered(*pair, kind, ask)
            rest = f"{'not ' if negated else ''}{_owner(b)} {word}"
            return _ask_is(a, rest) if question else f"{_is(a)} {rest}"
    return None


def _rewrite_passive_attitude(text):
    """"bob is thought by john to be dead" / "john thinks bob to be dead"."""
    verbs = {"thought": "thinks", "known": "knows", "said": "says"}
    m = re.fullmatch(rf"(.+?) {BE} (thought|known|said) by (.+?) to be (.+)", text)
    if m:
        x, verb, holder, pred = m.groups()
    else:
        m = re.fullmatch(rf"(.+?) {BE} (thought|known|said) to be (.+) by (.+)", text)
        if m:
            x, verb, pred, holder = m.groups()
    if m:
        holder = AS_SUBJECT.get(holder, holder)
        if _np(x) and _np(holder):
            form = verbs[verb]
            if holder in ("i", "you", "we", "they"):
                form = form[:-1]
            return f"{holder} {form} that {_is(x)} {pred}"
    m = re.fullmatch(rf"it {BE} (thought|known|said) by (.+?) that (.+)", text)
    if m and _np(AS_SUBJECT.get(m[2], m[2])):
        holder = AS_SUBJECT.get(m[2], m[2])
        form = verbs[m[1]]
        return f"{holder} {form[:-1] if holder in OWNER and holder not in ('he', 'she') else form} that {m[3]}"
    m = re.fullmatch(r"(.+? (?:thinks?|knows?|thought|knew)) (.+?) to be (.+)", text)
    if m and _np(m[2]):
        return f"{m[1]} that {_is(AS_SUBJECT.get(m[2], m[2]))} {m[3]}"
    m = re.fullmatch(r"in (.+) (?:opinion|view) (.+)", text) or re.fullmatch(
        r"(.+) (?:opinion|view|belief) is that (.+)", text)
    if m:
        words = m[1].split()
        last = _bare(words[-1])
        holder = " ".join(words[:-1] + [last]) if last else None
        if holder and _np(holder):
            verb = "think" if holder in ("i", "you", "we", "they") else "thinks"
            return f"{holder} {verb} that {m[2]}"
    return None


# -- questions --------------------------------------------------------------
def _negate(tree):
    return tree.children[0] if tree.name == "not" else TreeNode("not", [tree])


def as_question(tree):
    """A parsed statement (or question) as a yes/no question."""
    negated = False
    while tree.name == "not":
        negated, tree = not negated, tree.children[0]
    if tree.name in ("who", "query"):
        return None
    if tree.name != "question":
        if not tree.children:
            return None
        tree = tree.fx("question")
    return TreeNode("not", [tree]) if negated else tree


# phrase -> (judgement, True if the phrase means the opposite)
SAID = {"lying": ("lying", False), "fibbing": ("lying", False),
        "being dishonest": ("lying", False), "telling lies": ("lying", False),
        "telling a lie": ("lying", False), "telling the truth": ("lying", True),
        "being truthful": ("lying", True), "being honest": ("lying", True),
        "wrong": ("mistaken", False), "incorrect": ("mistaken", False),
        "mistaken": ("mistaken", False), "deluded": ("mistaken", False),
        "right": ("mistaken", True), "correct": ("mistaken", True)}
DID = {"lie": ("lying", False), "lied": ("lying", False),
       "tell a lie": ("lying", False), "tell lies": ("lying", False),
       "tell the truth": ("lying", True), "make a mistake": ("mistaken", False)}


def _judgement(text, clause=False):
    """clause: text follows "if" or "is it true that", so "john is lying" asks.
    On its own that word order is a statement, and it is left unread."""
    said = "|".join(SAID)
    m = re.fullmatch(rf"who (?:{BE}( not)? ({said})|(lied))", text)
    if m:
        name, opposite = ("lying", False) if m[3] else SAID[m[2]]
        if opposite == bool(m[1]):                     # "who is right" is not supported
            return TreeNode("query", [TreeNode(name, [TreeNode("who")])])
        return None
    m = re.fullmatch(rf"what (?:{BE} (.+?) (lying|wrong|incorrect|mistaken|deluded) about"
                     r"|did (.+?) (lie about|get wrong))", text)
    if m:
        holder = m[1] or m[3]
        name = "lying" if m[2] == "lying" or m[4] == "lie about" else "mistaken"
        if _np(holder):
            who = actor(holder.split())["tree"]
            return normalize_synonyms(TreeNode("query", [TreeNode(name, [who, TreeNode("what")])]))
        return None
    m = (re.fullmatch(rf"{BE}( not)? (.+?) ({said})", text)
         or re.fullmatch(rf"(?:do|does|did)( not)? (.+?) ({'|'.join(DID)})", text))
    if m:
        neg, holder, phrase = m.groups()
    elif clause:
        m = (re.fullmatch(rf"(.+?) {BE}( not)? ({said})", text)
             or re.fullmatch(rf"(.+?)(?: did( not)?)? ({'|'.join(DID)})", text))
        if not m:
            return None
        holder, neg, phrase = m.groups()
    else:
        return None
    if not _np(holder):
        return None
    name, opposite = SAID.get(phrase) or DID[phrase]
    tree = normalize_synonyms(TreeNode(name, [actor(holder.split())["tree"]])).fx("question")
    return TreeNode("not", [tree]) if bool(neg) != opposite else tree


def _about(holder, root, topic):
    """query(think(john, what)), optionally keeping only answers about a topic."""
    if not _np(holder):
        return None
    tree = TreeNode("query", [TreeNode(root, [actor(holder.split())["tree"], TreeNode("what")])])
    tree = normalize_synonyms(tree)
    if topic:
        topic = AS_SUBJECT.get(topic, topic)
        if not _np(topic):
            return None
        tree.topic = topic     # only used to filter the answers shown
    return tree


def _attitude_query(text):
    roots = {"think": "think", "thinks": "think", "thought": "think",
             "know": "know", "knows": "know", "knew": "know",
             "say": "say", "says": "say", "said": "say", "hope": "hope", "hopes": "hope",
             "hoped": "hope", "fear": "fear", "fears": "fear", "feared": "fear"}
    forms = "|".join(roots)
    m = re.fullmatch(rf"what (?:do|does|did) (.+?) ({forms})(?: (?:about|of|on) (.+))?", text)
    if m:
        return _about(m[1], roots[m[2]], m[3])
    # the word order after "tell me": "what john thinks about mary"
    m = re.fullmatch(rf"what (.+?) ({forms})(?: (?:about|of|on) (.+))?", text)
    if m and m[1].split()[0] not in DO_AUX:
        return _about(m[1], roots[m[2]], m[3])
    m = re.fullmatch(r"what is (.+?) (?:opinion|view|belief)(?: (?:about|of|on) (.+))?", text)
    if m:
        words = m[1].split()
        last = _bare(words[-1])
        if last:
            return _about(" ".join(words[:-1] + [last]), "think", m[2])
    return None


def _attitude(words):
    """"john thinks [that] ...", "does john believe ...", "john never said ..."."""
    roots = {"think": "think", "thinks": "think", "thought": "think",
             "know": "know", "knows": "know", "knew": "know",
             "say": "say", "says": "say", "said": "say", "hope": "hope", "hopes": "hope",
             "hoped": "hope", "fear": "fear", "fears": "fear", "feared": "fear"}
    i = next((k for k, w in enumerate(words) if w in roots), 0)
    if i == 0:
        return None
    holder, rest = words[:i], words[i + 1:]
    question = holder[0] in DO_AUX
    if question:
        holder = holder[1:]
    negated = "not" in holder
    holder = [w for w in holder if w != "not"]
    helper = bool(holder) and holder[-1] in DO_AUX
    if helper:
        holder = holder[:-1]
    if rest[:1] == ["that"]:
        rest = rest[1:]
    elif rest[:1] in (["to"], ["about"], ["by"]):
        return None
    if not _is_actor(holder) or actor(holder)["form"] == "object":
        return None
    if not (question or negated or helper) and not combine_features(
            [holder, [words[i]]], ["actor", "verb"])["valid"]:
        return None
    if not rest or _is_actor(rest):
        return None
    inner = code(" ".join(rest))
    if inner is None or not inner.children or inner.name in ("question", "who", "query"):
        return None
    tree = TreeNode(roots[words[i]], [normalize_synonyms(actor(holder)["tree"]), inner])
    if question:
        tree = tree.fx("question")
    return TreeNode("not", [tree]) if negated else tree


# "tell me who ...", "do you know if ..."
ASKING = (r"(?:(?:can|could|will|would) you )?tell me|do you know|i wonder|"
          r"i (?:want|would like|wants) to know|(?:can|could) you say")


def code(sentence, ask=None):
    """Sentence -> TreeNode, or None.

    ask: optional function that answers a yes/no tree (Table.question), used to
    tell whether a parent, child or sibling is male or female.
    """
    text = normalize(sentence)
    if not text:
        return None

    m = re.fullmatch(rf"(?:{ASKING}) ((?:who|what|if|whether|about|is it) .+)", text)
    if m:
        text = m[1]
        if text.startswith("about "):
            text = "who is " + text[6:]
        embedded = re.fullmatch(rf"who (?!{BE}\b)(.+) ({BE})", text)
        if embedded and (_np(embedded[1]) or embedded[1].endswith(" killer")):                      # "who mary is"
            text = f"who {embedded[2]} {embedded[1]}"
    m = re.fullmatch(r"(?:if|whether) (.+?)(?: or not)?", text)
    if m:
        inner = _judgement(m[1], clause=True) or code(m[1], ask)
        return None if inner is None else as_question(inner)
    m = re.fullmatch(r"(?:is it|it is)( not)? (true|false|the case) that (.+)", text)
    if m:
        asking = text.startswith("is it")
        inner = (_judgement(m[3], clause=True) if asking else None) or code(m[3], ask)
        if inner is None or not inner.children:
            return None
        if bool(m[1]) != (m[2] == "false"):
            inner = _negate(inner)
        return as_question(inner) if asking else inner
    if text.endswith(" or not"):
        text = text[:-7]
    m = re.fullmatch(r"(?:is|am|are|was)( not)? (.+?) (aware|sure|certain|convinced) that (.+)", text)
    if m:
        verb = "know" if m[3] == "aware" else "think"
        text = f"does{m[1] or ''} {m[2]} {verb} that {m[4]}"

    tree = _attitude_query(text) or _judgement(text)
    if tree is not None:
        return tree

    for rewrite in (_rewrite_of, _rewrite_passive_attitude):
        plainer = rewrite(text)
        if plainer is not None and plainer != text:
            return code(plainer, ask)
    tree = _attitude(text.split())
    if tree is not None:
        return tree
    for rewrite in (_rewrite_names, _rewrite_passive, _rewrite_killer):
        plainer = rewrite(text)
        if plainer is not None and plainer != text:
            return code(plainer, ask)
    plainer = _rewrite_family(text, ask)
    if plainer is not None and plainer != text:
        return code(plainer, ask)

    words = text.split()
    if words[0] in DO_AUX and words[-1] in ("die", "died") and _is_actor(words[1:-1]):
        return actor(words[1:-1])["tree"].fx("die").fx("question")
    return parse_core(text)


# -- answering (shared by ai.answer and the chatbot) ------------------------
def yes_no(table, eq):
    """Table.question, with "not" applied to the answer.  The engine cannot
    negate a lying / mistaken judgement itself, so it is done here."""
    negated = False
    while eq.name == "not":
        negated, eq = not negated, eq.children[0]
    value = table.question(eq)
    return value if value is None or not negated else not value


def is_question(eq):
    while eq.name == "not":
        eq = eq.children[0]
    return eq.name in ("question", "who", "query")


def keep_topic(eq, found):
    """For "what does john think about mary": drop answers without mary."""
    topic = getattr(eq, "topic", None)
    if topic is None or not found:
        return found
    wanted = {"i": {"you", "your"}, "you": {"i", "me", "my"}}.get(
        topic, {topic, topic + "'s"})
    if " " in topic:
        return [s for s in found if topic in s.split(" that ", 1)[-1]]
    return [s for s in found if wanted & set(s.split(" that ", 1)[-1].split())]


RESERVED = set(WORDS) | set(CONTRACTIONS) | {"a", "an", "the", "and", "or", "not", "is", "are",
                                             "am", "was", "who", "what", "why", "dead", "alive"}


RESERVED |= VALID_NOUNS | set(ADJECTIVE_OF.values())


def add_name(name):
    """Teach the library a new first name.  False if the word means something else."""
    name = name.strip().lower()
    if name in NAMES:
        return True
    if not name.isalpha() or len(name) < 2 or name in RESERVED or name in VERB_VOCAB:
        return False
    try:
        code(f"{name} is dead")
        return False                      # already a word the grammar reads
    except (ValueError, TypeError):
        pass
    NAMES.add(name)
    return True
