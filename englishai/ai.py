from .code import *
from .infer import *
from .code import _be
from . import sentences
from .reasoning import learn_into


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def describe_who(table, target, found):
    """Turn the list from Table.ask() into a sentence: "you are john and my father"."""
    asked = swap_pronouns(target)
    subject = term_text(asked)
    # if the answer includes a speaker, talk about "you" or "i" directly
    for person in ("you", "i"):
        if person in found:
            asked, subject = TreeNode(person), person
            break
    others = [x for x in found if x != subject]
    if not others:
        if asked.children:
            return f"i do not know who {subject} is"
        return f"i know nothing more about {'me' if subject == 'i' else subject}"
    verb = _be(asked)
    if asked.children:
        # "john's wife is mary", not "mary and tom's mother": skip a second name for her
        def same(name, other):
            if not other.endswith(("'s mother", "'s father")):
                return False
            eq = _parse(f"is {name} {other}", table)
            return isinstance(eq, TreeNode) and table.ask(eq) is True
        known = [x for x in others if " " not in x]
        others = [x for x in others if not any(same(n, x) for n in known)]
    # several descriptions can fit one person, so count distinct names
    names = [x for x in others if " " not in x]
    if asked.name in table.relations and len(names) > 1:
        subject, verb = subject + "s", "are"
    return f"{subject} {verb} {_join(others)}"


def _parse(sentence, table):
    try:
        return code(sentence, ask=table.question)
    except Exception as e:
        return str(e) or "could not parse"


def answer(text, return_table=False):
    """Answers one line per question.  Rejected statements are reported first."""
    def helper(block):
        context, question = block.strip().split("\n\n")
        context, question = context.strip().splitlines(), question.strip().splitlines()
        t = Table()
        lines = []
        for item in context:
            reason = learn_into(t, item)       # facts and rules
            if reason:
                lines.append(f"rejected: {item} ({reason})")
        for item in question:
            special = sentences.ask(t, item)
            if special:
                lines.append(str(special[1]))
                continue
            eq = _parse(item, t)
            if not isinstance(eq, TreeNode):
                lines.append(f"not understood: {item} ({eq or 'no meaning found'})")
            elif eq.name in ["query", "who"]:
                found = t.ask(eq)
                if found is None:
                    lines.append("None")
                elif eq.name == "who":
                    lines.append(describe_who(t, eq.children[0], found))
                else:
                    found = keep_topic(eq, found)
                    lines.append(", ".join(found) if found else "nothing that i know of")
            else:
                lines.append(str(yes_no(t, eq)))
        return "\n".join(lines), t

    results = [helper(block) for block in text.strip().split("\n\n\n")]
    out = "\n\n".join(r[0] for r in results)
    if return_table:
        tables = [r[1] for r in results]
        return out, tables[0] if len(tables) == 1 else tables
    return out
