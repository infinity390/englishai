"""englishai chatbot.  Run:  englishai.chatbot()"""
import copy
import re
import traceback

from .ai import describe_who
from .base import TreeNode
from .sentences import (Unclear, ask, split_message, tell, _clean,
                        _resolve_pronouns)
from .code import add_name, code, is_question, keep_topic, normalize, say_fact, yes_no
from .infer import Table, swap_pronouns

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
  commands:    help, memory, undo, forget that ..., reset, bye
In what you type, "i" means you and "you" means me."""

def tidy(text):
    """Lower case, no punctuation.  code() handles short forms and synonyms."""
    text = text.lower().replace("\u2019", "'")
    return " ".join(re.sub(r"[.?!,;:]+", " ", text).split())


class ChatBot:
    def __init__(self):
        self.reset()

    def reset(self):
        self.table = Table()
        self.told = []       # statements accepted so far
        self.history = []    # earlier tables, for undo

    def reply(self, text):
        line = tidy(text)
        if not line:
            return "say something, or type help."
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
        if line.startswith("forget "):
            return self.forget(re.sub(r"^forget (that )?", "", line))
        # one message may hold several sentences
        replies, earlier = [], []
        for s in split_message(text):
            clause = _clean(s)
            if earlier and re.search(r"\b(he|she|him|her)\b", clause):
                try:
                    clause = _resolve_pronouns(earlier + [clause], self.table.question)[-1]
                except Unclear as e:
                    replies.append(str(e) + ".")
                    continue
                s = clause + ("?" if s.endswith("?") else "")
            earlier.append(clause)
            replies.append(self.sentence(s))
        return "\n".join(replies)

    def sentence(self, text):
        line = tidy(text)
        special = ask(self.table, text)
        if special:
            kind, value = special
            if kind == "value":
                return {True: "yes.", False: "no."}.get(value, "i do not know.")
            return value if value.endswith(".") else value + "."
        try:
            eq = code(line, ask=self.table.question)
        except Exception:
            eq = None          # may still be a compound statement
        if eq is not None and is_question(eq):
            return self.answer_question(eq)
        return self.learn(text)

    def learn(self, text):
        before = copy.deepcopy(self.table)
        reason = tell(self.table, text)
        if reason:
            if reason.startswith("not understood"):
                return "i do not understand that. i may not know one of those words."
            return f"i cannot accept that: {reason}."
        self.history.append(before)
        self.told.append(tidy(text))
        return "okay."

    def forget(self, what):
        """Drop one thing you told me, then rebuild from the rest."""
        wanted = normalize(what)
        index = next((i for i, s in enumerate(self.told) if normalize(s) == wanted), None)
        if index is None:
            return "you did not tell me that in those words. type memory to see what you told me."
        rest = self.told[:index] + self.told[index + 1:]
        saved = (self.table, self.told, self.history)
        self.reset()
        for s in rest:
            if self.learn(s) != "okay.":
                self.table, self.told, self.history = saved
                return f"i cannot forget that, because \"{s}\" depends on it."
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
        return "\n".join(["you told me:"] + ["  " + s for s in self.told]
                         + ["so i hold these facts:"]
                         + ["  " + s for s in facts + self.table.minds()])


def chatbot():
    """Start chatting in the terminal.  Type bye to leave."""
    bot = ChatBot()
    print("englishai 10. type help for examples, bye to leave.")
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

