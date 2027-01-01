"""englishai chatbot.  Run:  englishai.chatbot()"""
import copy
import re
import traceback

from .ai import describe_who
from .base import TreeNode
from .code import (NeedGender, code, is_question, keep_topic, say_fact,
                   yes_no)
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
  commands:    help, memory, undo, reset, bye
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
        try:
            eq = code(line, ask=self.table.question)
        except NeedGender as e:
            whom = str(e).split(" if ")[1].split(" is a boy")[0]
            whom = {"i": "you are", "you": "i am"}.get(whom, whom + " is")
            return f"first tell me whether {whom} a boy or a girl."
        except Exception:
            return "i do not understand that. i may not know one of those words."
        if eq is None:
            return "i do not understand that."
        if is_question(eq):
            return self.answer_question(eq)
        return self.learn(line, eq)

    def learn(self, line, eq):
        before = copy.deepcopy(self.table)
        if not self.table.context(eq):
            return f"i cannot accept that: {self.table.last_error}."
        self.history.append(before)
        self.told.append(line)
        return "okay."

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
                         + ["so i hold these facts:"] + ["  " + s for s in facts])


def chatbot():
    """Start chatting in the terminal.  Type bye to leave."""
    bot = ChatBot()
    print("englishai 5. type help for examples, bye to leave.")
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

