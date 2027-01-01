"""englishai chatbot.  Run:  englishai.chatbot()"""
import copy
import re
import traceback

from .ai import describe_who
from .base import TreeNode
from .code import code, say_fact
from .infer import Table, swap_pronouns

HELP = """Tell me things, or ask me things.
  statements:  i am john / mary is my mother / john kills mary
               john thinks that mary is alive / john says that mary is alive
  questions:   who am i / is mary dead / who killed mary / what does john know
               is john lying / what is john wrong about
  commands:    help, memory, undo, reset, bye
In what you type, "i" means you and "you" means me."""

SHORT_FORMS = {"i'm": "i am", "you're": "you are", "isn't": "is not",
               "aren't": "are not", "don't": "do not", "doesn't": "does not",
               "didn't": "did not", "who's": "who is", "what's": "what is"}


def tidy(text):
    """Lower case, no punctuation, short forms written out."""
    text = text.lower().replace("\u2019", "'")
    text = re.sub(r"[.?!,;:]+", " ", text)
    return " ".join(SHORT_FORMS.get(word, word) for word in text.split())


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
            eq = code(line)
        except Exception:
            return "i do not understand that. i may not know one of those words."
        if eq is None:
            return "i do not understand that."
        if eq.name in ("who", "query", "question") or (
                eq.name == "not" and eq.children[0].name == "question"):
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
        # "is john not a boy" arrives as not(question(...))
        if eq.name == "not":
            eq = TreeNode("not", [eq.children[0].children[0]]).fx("question")
        if eq.name == "who":
            found = self.table.ask(eq)
            if found is None:
                return "i do not know."
            return describe_who(self.table, eq.children[0], found)
        if eq.name == "query":
            found = self.table.ask(eq)
            return ", ".join(found) if found else "nothing that i know of."
        value = self.table.question(eq)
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

