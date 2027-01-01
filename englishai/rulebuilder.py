"""Building and inspecting rules in conversation.

    new rule            conditions one line at a time, with feedback after each
    rules               the rules taught so far, numbered
    check rule 1 for x  which conditions hold, fail or are unknown for x
    delete rule 1
"""
import re

from .base import TreeNode, replace
from .code import term_text, yes_no
from .infer import swap_pronouns
from .reasoning import is_rule
from .rulelang import (ADJ, Unsupported, _names, expand_logic, paraphrase, parse_rule,
                       say, with_subject)

START = re.compile(r"(?:new|make|build|create)(?: a)?(?: new)? rule")
CHECK = re.compile(r"(?:check rule (\d+) for|why (?:does not|doesn't|doesnt) rule (\d+) apply to) (\w+)")
DELETE = re.compile(r"(?:delete|remove|forget) rule (\d+)")
INTRO = ("let us build a rule. give me one condition per line, such as \"is rich\" or "
         "\"has two friends\".\nstart a line with \"or\" for another way. then say "
         "\"then they are happy\".\nalso: show, back, cancel.")


def handle(bot, text, line):
    """A reply if this message is about building or managing rules, else None."""
    if bot.draft is not None:
        return _step(bot, text, line)
    if START.fullmatch(line):
        bot.draft = {"ways": [[]], "then": None}
        return INTRO
    if line in ("rules", "show rules", "list rules"):
        rules = _rules(bot)
        return "\n".join(f"{n}. {s}" for n, s in enumerate(rules, 1)) or "you have not taught me any rules."
    m = CHECK.fullmatch(line)
    if m:
        return _check(bot, int(m[1] or m[2]), m[3])
    m = DELETE.fullmatch(line)
    if m:
        rules, n = _rules(bot), int(m[1])
        return bot.forget(rules[n - 1]) if 0 < n <= len(rules) else "there is no rule with that number."
    return None


def _rules(bot):
    return [s for s in bot.told if is_rule(s)]


# -- the builder ---------------------------------------------------------------
def _way(lines):
    """The lines of one way, joined by "and", as a condition about "someone"."""
    text = " and ".join(lines)
    options = expand_logic(text)
    subjects = [with_subject(o) for o in options]
    for lead in ("", "someone ", "someone is "):       # keep the brackets if we can
        if all(s == lead + o for s, o in zip(subjects, options)):
            return lead + text
    return " or ".join(subjects)


def _condition(ways):
    return " or ".join(_way(way) for way in ways if way)


def _sentence(draft):
    return f"if {_condition(draft['ways'])} then {draft['then']}"


def _who(bot, alternatives, distinct):
    """The people who meet any of the alternatives now."""
    names = []
    for atoms in alternatives:
        # the subject is whoever the first condition is about
        for env in bot.table.matches(atoms, distinct):
            term = env.get("x")
            if term is not None:
                name = term_text(swap_pronouns(term))
                if name not in names:
                    names.append(name)
    return ", ".join(names) if names else "nobody that i know of"


def _clause(line):
    """One typed line -> a piece of the condition, bracketed if it offers a choice."""
    outside, before = line, None
    while outside != before:
        before, outside = outside, re.sub(r"\([^()]*\)", "", outside)
    if not re.search(r"\bor\b", outside):
        return line
    if "(" not in line:                        # "is tall or strong"
        options = [o.strip() for o in re.split(r"\bor\b", line)]
        lead = options[0].split()[0]
        for i in range(1, len(options)):
            head = options[i].split()[:1]
            if head and (head[0] in ADJ or head[0] in ("a", "an")) and lead in ("is", "are"):
                options[i] = "is " + options[i]
        line = " or ".join(options)
    return "(" + line + ")"


def _step(bot, text, line):
    draft = bot.draft
    if line in ("cancel", "stop", "quit"):
        bot.draft = None
        return "all right, i dropped that rule."
    if text.strip().endswith("?"):             # ask things without losing the draft
        bot.draft = None
        try:
            return bot.reply(text) + "\n(still building your rule.)"
        finally:
            bot.draft = draft
    if draft["then"] is not None:
        if line in ("yes", "y", "save"):
            bot.draft = None
            return bot.learn(_sentence(draft))
        if line in ("no", "n", "back"):
            draft["then"] = None
            return "not saved. change the conditions, give a new \"then ...\", or cancel."
        return "save it? say yes, no or cancel."
    if line == "show":
        return "so far: if " + (_condition(draft["ways"]) or "...")
    if line == "back":
        ways = draft["ways"]
        if not ways[-1] and len(ways) > 1:
            ways.pop()
        if not ways[-1]:
            return "there is nothing to take back."
        gone = ways[-1].pop()
        return "removed: " + gone
    if line == "done":
        return "now say what follows, such as \"then they are happy\"."
    typed = " ".join(text.lower().replace("\u2019", "'").split()).rstrip(" .!;")
    if typed.startswith("then "):
        return _finish(bot, typed[5:])
    ways = [list(w) for w in draft["ways"]]
    if typed.startswith("or ") and ways[-1]:
        ways.append([])
        typed = typed[3:]
    typed = re.sub(r"^(?:if|and) ", "", typed)
    try:
        ways[-1].append(_clause(typed))
        # try it with a harmless conclusion, to see how it reads
        alternatives, _, distinct = parse_rule(f"if {_condition(ways)} then they are happy")
    except (Unsupported, IndexError) as e:
        return f"i could not add that: {e}. try again, or cancel."
    draft["ways"] = ways
    read = paraphrase((alternatives, [TreeNode("happy", [TreeNode("x")])], distinct))
    return (f"added. so far: {read[:read.rindex(', then ')]}\n"
            f"true now of: {_who(bot, alternatives, distinct)}.")


def _finish(bot, then):
    draft = bot.draft
    if not _condition(draft["ways"]):
        return "give me at least one condition first."
    trial = dict(draft, then=then)
    try:
        parsed = parse_rule(_sentence(trial))
    except Unsupported as e:
        return f"i cannot use that ending: {e}."
    draft["then"] = then
    return (f"the rule: {paraphrase(parsed)}.\n"
            f"it would apply now to: {_who(bot, parsed[0], parsed[2])}.\nsave it? (yes / no)")


# -- why a rule does or does not apply ------------------------------------------
def _check(bot, number, name):
    rules = _rules(bot)
    if not 0 < number <= len(rules):
        return "there is no rule with that number."
    alternatives, _, distinct = parse_rule(rules[number - 1])
    who = TreeNode({"me": "i", "i": "i", "you": "you"}.get(name, name))
    shown = swap_pronouns(who).name
    out = [f"rule {number} for {shown}: {rules[number - 1]}"]
    for k, atoms in enumerate(alternatives, 1):
        if len(alternatives) > 1:
            out.append(f"way {k}:")
        atoms = [replace(a, TreeNode("x"), who) for a in atoms]
        loose = sorted(_names(atoms))
        words = dict(zip(loose, ["someone", "another person", "a third person", "a fourth person"]))
        plain = [a for a in atoms if not _names([a])]
        joint = [a for a in atoms if _names([a])]
        for atom in plain:
            value = yes_no(bot.table, atom.fx("question"))
            mark = {True: "holds  ", False: "fails  "}.get(value, "unknown")
            out.append(f"  {mark} {say(swap_pronouns(atom), words)}")
        if joint:                              # these share people: one test
            mark = "holds  " if bot.table.matches(joint, distinct) else "unknown"
            out.append(f"  {mark} " + " and ".join(say(swap_pronouns(a), words) for a in joint))
    return "\n".join(out)
