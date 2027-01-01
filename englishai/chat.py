"""englishai chatbot.  Run:  englishai.chatbot()"""
import copy
import re
import traceback

from .ai import describe_who
from .base import TreeNode
from .sentences import (KINDS, Unclear, ask, split_message, tell, _clean,
                        _resolve_pronouns)
from .code import (add_name, as_question, code, is_question, keep_topic, normalize, say_fact,
                   term_text, yes_no)
from .infer import Table, swap_pronouns
from .reasoning import (conflict, is_rule, learn_into, needed_for, sentences_of,
                        suppose_and_ask, support, truth, what_if)
from .code import RESERVED, VERB_VOCAB
from .base import NAMES
from .rulelang import Parser, Unsupported, paraphrase, parse_rule
from . import rulebuilder

HELP = """Tell me things, or ask me things.
  statements:  i am john / mary is my mother / john kills mary
               john thinks that mary is alive / john says that mary is alive
  questions:   who am i / is mary dead / who killed mary / what does john know
               is john lying / what is john wrong about
  other ways:  mary was killed by john / the father of alice is john
               alice has a sister named lucy / john and alice are siblings
               is it true that mary is alive / tell me who killed john
               is john telling the truth / what did bob claim
  compound:    mary is dead but john thinks she is alive
               lucy and emma are my sisters / alice's parents are john and mary
  more asking: mary is dead, right? / is mary dead or alive
               who are my sisters / how many sisters do i have
               does alice have a brother / why is mary dead
  family:      bob is my uncle / mary is john's wife / tom is my best friend
  describing:  john is tall / mary is asleep / bob is rich
  roles:       john is mary's teacher / bob employs tom / sam is my enemy
  comparing:   john is taller than bob / who is older than me
  living:      sam is a dog / is sam an animal / tom is an engineer
  ordering:    john is faster than bob / anna is north of lisa
  names:       add name zara
  rules:       if someone is rich then they are happy / every dog is happy
  reasons:     why? / how do you know  (after a yes-or-no question)
  supposing:   what if john is rich / if john were rich, would he be happy?
  harder rules:
               if someone is rich or famous and not sad then they are happy
               if someone is someone else's friend then they trust them
               anyone who has a rich friend is lucky
               every girl who has a husband is happy
               if someone has killed a rich man then they are sad
  logic:       if someone is rich and (tall or strong) then they are happy
               if someone is at least 2 of (rich, tall, kind) then they are lucky
               if someone has at least two friends then they are popular
  new words:   define successful as rich and (famous or popular)
  builder:     new rule  (then one condition per line)
  managing:    rules / check rule 1 for john / delete rule 1
  goals:       what would make john happy
  searching:   who is a girl and has a husband / is anyone happy
  commands:    help, memory, undo, forget that ..., reset, bye
In what you type, "i" means you and "you" means me."""

def tidy(text):
    """Lower case, no punctuation.  code() handles short forms and synonyms."""
    text = text.lower().replace("\u2019", "'")
    return " ".join(re.sub(r"[.?!,;:]+", " ", text).split())


CRISIS = re.compile(r"\bi (?:want|wanna|would like|am going|plan) (?:to )?"
                    r"(?:die|kill myself|end my life|hurt myself)\b|\bkill(?:ing)? myself\b")
CRISIS_REPLY = ("i am really sorry you are feeling this way. i am only a small program, and "
                "you deserve a real person now. please call someone you trust, or your local "
                "emergency number. in india you can call tele-manas on 14416, free, day or night. "
                "are you safe at the moment?")
WHY = re.compile(r"why|why not|why is that|how do you know(?: that)?|how come|explain(?: that)?")
SMALL_TALK = {
    "how are you": "i am fine, thank you for asking. how are you?",
    "who are you": None,      # a real question for the table
    "what can you do": "i remember what you tell me, work out what follows, and say why. type help.",
    "good morning": "good morning. what is on your mind?",
    "good night": "good night.",
}
ACKS = ("okay.", "got it.", "i see.", "noted.")
NOT_NAMES = {"every", "all", "each", "no", "if", "then", "or", "unless", "someone", "somebody",
             "anyone", "anybody", "everyone", "whenever", "when", "else", "either", "forget"}


def swap_word(word):
    return {"i": "you", "you": "i", "your": "my", "my": "your"}.get(word, word)


class ChatBot:
    def __init__(self, chatty=False):
        """chatty: vary replies and mention what follows from each statement."""
        self.chatty = chatty
        self.reset()

    def reset(self):
        self.table = Table()
        self.told = []       # statements accepted so far
        self.history = []    # earlier tables, for undo
        self.asked = None    # the last yes-no question, for "why"
        self.unsure = None   # (new name, statement) waiting for a yes
        self.recent = []     # names last talked about, for "he" and "she"
        self.draft = None    # a rule being built line by line

    def reply(self, text):
        line = tidy(text)
        if not line:
            return "say something, or type help."
        if CRISIS.search(line):
            return CRISIS_REPLY
        if self.unsure:
            name, statement = self.unsure
            self.unsure = None
            if line in ("yes", "y"):
                add_name(name)
                return self.learn(statement)
            if line in ("no", "n"):
                return "all right, i will leave that."
        built = rulebuilder.handle(self, text, line)
        if built is not None:
            return built
        if SMALL_TALK.get(line):
            return SMALL_TALK[line]
        if WHY.fullmatch(line):
            return self.explain()
        m = re.fullmatch(r"(?:what if|what happens if|suppose(?: that)?) (.+)", line)
        if m:
            return self.suppose(m[1])
        supposed = suppose_and_ask(self.table, text)
        if supposed:
            return self.suppose_question(*supposed)
        m = re.fullmatch(r"what (?:would|will) (?:make|prove) (\S+) (.+)", line)
        if m:
            return self.goal(f"is {m[1]} {m[2]}")
        if is_rule(text):
            return self.learn(text.strip())
        if line in ("hi", "hello", "hey"):
            return "hello. tell me something, or type help."
        if line in ("thanks", "thank you"):
            return "you are welcome."
        if line == "help":
            return HELP
        if line == "reset":
            self.reset()
            return "i have forgotten everything."
        if line == "undo":
            if not self.history:
                return "there is nothing to undo."
            self.table = self.history.pop()
            return "forgotten: " + self.told.pop()
        if line == "memory":
            return self.memory()
        m = re.fullmatch(r"(?:add name|learn name) (\S+)", line)
        if m:
            if add_name(m[1]):
                return f"okay, {m[1]} is a name."
            return f"i cannot use {m[1]} as a name."
        if line in ("forget", "forget that"):
            return "forget what? say forget that ..., or undo for the last thing."
        if line.startswith("forget "):
            return self.forget(re.sub(r"^forget (that )?", "", line))
        # one message may hold several sentences
        replies, earlier = [], []
        for s in split_message(text):
            clause = _clean(s)
            if not earlier and not is_rule(s):
                try:
                    clause, s = self.refer(clause, s)
                except Unclear as e:
                    replies.append(str(e) + ".")
                    continue
            if earlier and re.search(r"\b(he|she|him|her)\b", clause):
                try:
                    clause = _resolve_pronouns(earlier + [clause], self.table.question)[-1]
                except Unclear as e:
                    replies.append(str(e) + ".")
                    continue
                s = clause + ("?" if s.endswith("?") else "")
            earlier.append(clause)
            replies.append(self.sentence(s))
            named = [w.removesuffix("'s") for w in clause.split()]
            named = [w for w in dict.fromkeys(named) if w in NAMES]
            if named:                      # newest first, a short memory
                self.recent = (named + [n for n in self.recent if n not in named])[:max(3, len(named))]
        return "\n".join(replies)

    def refer(self, clause, original):
        """Replace "he"/"she" that points back to an earlier message."""
        words = clause.split()
        spots = [i for i, w in enumerate(words) if w in ("he", "she", "him", "her")]
        if not spots or any(w.removesuffix("'s") in NAMES for w in words[:spots[0]]):
            return clause, original
        pronoun = words[spots[0]]
        male = pronoun in ("he", "him")
        match = [n for n in self.recent if self.table.question(code(
            f"is {n} a {'boy' if male else 'girl'}")) is True]
        if not match:                      # nobody of known sex: a single name will do
            match = [n for n in self.recent if self.table.question(code(
                f"is {n} a {'girl' if male else 'boy'}")) is not True]
        if len(match) != 1:
            raise Unclear(f"i do not know who \"{pronoun}\" is here; use the name")
        for i in spots:
            owns = words[i] == "her" and i + 1 < len(words) and words[i + 1] in KINDS
            if words[i] == pronoun or (pronoun, words[i]) in (("he", "him"), ("she", "her")):
                words[i] = match[0] + ("'s" if owns else "")
        clause = " ".join(words)
        return clause, clause + ("?" if original.endswith("?") else "")

    def suppose_question(self, supposed, question):
        trial = copy.deepcopy(self.table)
        reason = learn_into(trial, supposed)
        if reason:
            return f"that could not be so: {reason}."
        try:
            value = truth(trial, question)
        except Exception:
            return "i understand the supposing, but not the question after it."
        word = {True: "yes", False: "no"}.get(value, "i could not tell")
        return f"supposing that, {word}."

    def goal(self, question):
        try:
            value = truth(self.table, question)
        except Exception:
            return "i do not understand that goal."
        if value is not None:
            return "that is already so." if value else "nothing could: i know it is not so."
        options = needed_for(self.table, self.told, question)
        if not options:
            return "none of the rules you taught me would show that."
        return "it would follow if " + ", or if ".join(" and ".join(o) for o in options) + "."

    def sentence(self, text):
        line = tidy(text)
        found = self.search(line)
        if found:
            return found
        special = ask(self.table, text)
        if special:
            kind, value = special
            if kind == "value":
                self.asked = text
                return {True: "yes.", False: "no."}.get(value, "i do not know.")
            return value if value.endswith(".") else value + "."
        try:
            eq = code(line, ask=self.table.question)
        except Exception:
            eq = None          # may still be a compound statement
        if eq is not None and is_question(eq):
            self.asked = None if eq.name in ("who", "query") else text
            return self.answer_question(eq)
        return self.learn(text)

    def search(self, line):
        """Questions with rich descriptions: "who is a girl and has a husband",
        "is anyone happy", "is bob a killer"."""
        text = normalize(line)
        m = re.fullmatch(r"who (.+)", text)
        anyone = re.fullmatch(r"(is|does|has|did) (?:anyone|someone|anybody|somebody) (.+)", text)
        killer = re.fullmatch(r"is (\w+) (an? (?:\w+ )?(?:killer|murderer|lover|hater))", text)
        if m:
            words = "someone " + m[1]
        elif anyone:
            words = "someone " + (anyone[2] if anyone[1] == "did" else f"{anyone[1]} {anyone[2]}")
        elif killer:
            words = f"{killer[1]} is {killer[2]}"
        else:
            return None
        parser = Parser()
        try:
            atoms = parser.clauses(words.split())
        except (Unsupported, ValueError):
            return None
        # leave the simple "who" questions to the older, richer answers
        if m and not (" and " in text or " or " in text or re.search(
                r"who (?:is (?:a|an|dead|alive)|has|killed)\b", text)):
            return None
        envs = self.table.matches(atoms, parser.distinct)
        if killer:
            return "yes." if envs else "i do not know."
        who = []
        for env in envs:
            term = env.get(parser.slots.get("x"))
            if term is not None:
                name = term_text(swap_pronouns(term))
                if name not in who:
                    who.append(name)
        if anyone:
            return f"yes: {', '.join(who)}." if who else "not that i know of."
        if who:
            return ", ".join(who) + "."
        return "nobody that i know of." if any(w in text.split() for w in (
            "killer", "murderer", "lover", "hater")) else None

    def unclear(self, text):
        """"my brother" when there are several: say who they are."""
        m = re.search(rf"\b(my|your|\w+'s) (\w+)\b", normalize(text))
        if not m or m[2] not in KINDS:
            return None
        owner = {"my": "i", "your": "you"}.get(m[1], m[1][:-2])
        node = self.table.create_node(TreeNode(owner), 0)
        if node is None:
            return None
        people = self.table._targets(node, m[2])
        if len(people) < 2:
            return None
        names = [term_text(swap_pronouns(self.table._term_for(i)))
                 for i in sorted(people) if self.table._term_for(i) is not None]
        unnamed = len(people) - len(names)
        listed = ", ".join(names + ([f"{unnamed} you have not named"] if unnamed else []))
        return f"i know of {len(people)} {m[2]}s here ({listed}). which one? use the name."

    def learn(self, text):
        before = copy.deepcopy(self.table)
        known = set(sentences_of(before)) if self.chatty else set()
        reason = learn_into(self.table, text)
        if reason:
            if reason.startswith("not understood"):
                return self.new_name(text) or (
                    "i do not understand that. i may not know one of those words.")
            if "unclear who is meant" in reason and self.unclear(text):
                return self.unclear(text)
            answer = f"i cannot accept that: {reason}."
            if "contradicts" in reason and self.told:
                clash = conflict(self.told, text)
                if clash:
                    answer += " it clashes with what you said: " + "; ".join(clash) + "."
                else:
                    answer += " it clashes with something i assume without being told."
            return answer
        self.history.append(before)
        # keep the commas: lists and rules are replayed from this text
        kept = " ".join(text.lower().replace("\u2019", "'").split()).rstrip(" .!?;")
        self.told.append(kept)
        if not self.chatty:
            return "okay."
        reply = ACKS[len(self.told) % len(ACKS)]
        said = normalize(text)
        if is_rule(text):
            return f"{reply} i read that as: {paraphrase(parse_rule(text))}."

        def plain(sentence):          # the same words whoever is speaking
            swap = {"i": "you", "my": "your", "am": "is", "are": "is", "was": "is"}
            return {swap.get(w, w) for w in normalize(sentence).split()}

        held = sentences_of(self.table)
        news = [s for s in held
                if s not in known and normalize(s) != said
                and plain(s) != plain(said) and plain(s) != {swap_word(w) for w in plain(said)}
                and "'s " not in s.split(" is ")[0]       # "john's father is ..." reads badly
                and not (s.endswith("'s spouse") or s.endswith("your spouse"))]
        if news:
            reply += " so i also gather that " + " and ".join(news[:2]) + "."
        return reply

    def new_name(self, text):
        """If one unknown word would make sense as a name, ask about it."""
        for word in tidy(text).split():
            if word in NAMES or word in NOT_NAMES or word in RESERVED or word in VERB_VOCAB or not add_name(word):
                continue
            works = tell(copy.deepcopy(self.table), text) is None
            NAMES.discard(word)            # only keep it if the person agrees
            if works:
                self.unsure = (word, text)
                return f"i do not know the word {word}. is it a person's name? (yes / no)"
        return None

    def explain(self):
        if not self.asked:
            return "ask me a yes-or-no question first, then ask why."
        value = truth(self.table, self.asked)
        if value is None:
            options = needed_for(self.table, self.told, self.asked)
            hint = (" it would follow if " + ", or if ".join(" and ".join(o) for o in options)
                    + "." if options else "")
            return "i cannot tell either way: nothing you told me settles it." + hint
        word = "yes" if value else "no"
        reasons = support(self.told, self.asked, value)
        if not reasons:
            return f"{word}, from what i assume without being told (such as what names usually mean)."
        return f"{word}, because you told me: " + "; ".join(reasons) + "."

    def suppose(self, supposition):
        news, reason = what_if(self.table, supposition)
        if reason:
            if reason.startswith("not understood"):
                return "i do not understand that supposition."
            return f"that could not be so: {reason}."
        news = [s for s in news if normalize(s) != normalize(supposition)]
        if not news:
            return "nothing new would follow that i can see."
        return "then " + "; ".join(news) + ". (only supposing: i have not stored it.)"

    def forget(self, what):
        """Drop one thing you told me, then rebuild from the rest."""
        wanted = normalize(what)
        index = next((i for i, s in enumerate(self.told) if normalize(s) == wanted), None)
        if index is None:
            try:                      # it may be something i worked out
                question = as_question(code(what, ask=self.table.question))
                if yes_no(self.table, question) is True:
                    reasons = support(self.told, "is it true that " + what, True)
                    if reasons:
                        return ("you did not say that directly. it follows from: "
                                + "; ".join(reasons) + ". forget one of those.")
            except Exception:
                pass
            return "you did not tell me that in those words. type memory to see what you told me."
        rest = self.told[:index] + self.told[index + 1:]
        saved = (self.table, self.told, self.history)
        self.reset()
        chatty, self.chatty = self.chatty, False      # replay wants plain "okay."
        try:
            for s in rest:
                if self.learn(s) != "okay.":
                    self.table, self.told, self.history = saved
                    return f"i cannot forget that, because \"{s}\" depends on it."
        finally:
            self.chatty = chatty
        return "forgotten: " + saved[1][index]

    def answer_question(self, eq):
        if eq.name == "who":
            found = self.table.ask(eq)
            if found is None:
                return "i do not know."
            return describe_who(self.table, eq.children[0], found)
        if eq.name == "query":
            found = self.table.ask(eq)
            found = keep_topic(eq, found)
            return ", ".join(found) if found else "nothing that i know of."
        value = yes_no(self.table, eq)
        return {True: "yes.", False: "no."}.get(value, "i do not know.")

    def memory(self):
        if not self.told:
            return "you have not told me anything yet."
        facts = []
        for fact in self.table.facts():
            swapped = tuple(swap_pronouns(x) if isinstance(x, TreeNode) else x for x in fact)
            facts.append(say_fact(swapped))
        # leave out "x knows that P" / "x thinks that P" that only echo the facts
        minds = self.table.minds()
        known = {s.replace(" knows that ", " | ").replace(" know that ", " | ") for s in minds}
        minds = [s for s in minds
                 if not (re.search(r" thinks? that ", s)
                         and re.sub(r" thinks? that ", " | ", s) in known)
                 and not (re.search(r" knows? that ", s)
                          and re.split(r" knows? that ", s)[1] in facts)]
        held = ["  " + s for s in facts + minds]
        return "\n".join(["you told me:"] + ["  " + s for s in self.told]
                         + (["so i hold these facts:"] + held if held else []))


def chatbot():
    """Start chatting in the terminal.  Type bye to leave."""
    bot = ChatBot(chatty=True)
    print("englishai 13. type help for examples, bye to leave.")
    while True:
        try:
            text = input("you> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if tidy(text) in ("bye", "exit", "quit"):
            print("bot> goodbye.")
            break
        try:
            print("bot>", bot.reply(text))
        except Exception:
            traceback.print_exc()
            print("bot> something went wrong inside me. that was a bug.")

