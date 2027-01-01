"""Reasoning on top of the Table: explanations, conflicts, taught rules, what-if.

Nothing here is specific to one kind of fact.  Explanations are found by
replaying what you said and dropping every statement the answer does not need,
so they cover every built-in rule, attitude and taught rule.
"""
import copy
import re

from .base import TreeNode, replace
from .code import code, is_question, normalize, say_fact, yes_no
from .infer import Table, swap_pronouns
from .rulelang import (VARIABLES, Unsupported, _names, paraphrase, parse_rule, say,
                       split_rule)
from .sentences import ask, tell

QUESTION = re.compile(
    r"(?:if|suppose(?: that)?|what if) (.+?)(?:\s*,\s*(?:then )?| then )"
    r"((?:is|am|are|was|does|do|did|would|will|can)\b.+)")


def _tidy(sentence):
    return " ".join(re.sub(r"[.!?]+", " ", sentence.lower().replace("\u2019", "'")).split())


def is_rule(sentence):
    return split_rule(sentence) is not None


def learn_into(table, sentence):
    """Store a statement or a rule.  None on success, else the reason."""
    if not is_rule(sentence):
        return tell(table, sentence)
    try:
        parsed = parse_rule(sentence)
    except Unsupported as e:
        return str(e)
    if not table.add_rule(*parsed):
        return "that rule contradicts what I already know"
    return None


def needed_for(table, told, question):
    """What would make "is john happy" true, going by the taught rules.

    Returns a list of alternatives, each a list of the sentences still missing.
    """
    try:
        goal = code(normalize(question), ask=table.question)
    except Exception:
        return []
    if goal is None or goal.name != "question":
        return []
    goal = goal.children[0]
    if len(goal.children) != 1 or goal.children[0].children:
        return []
    who = goal.children[0]
    out = []
    for sentence in told:
        if not is_rule(sentence):
            continue
        try:
            alternatives, conclusions, distinct = parse_rule(sentence)
        except Unsupported:
            continue
        for end in conclusions:
            if end.name != goal.name or len(end.children) != 1:
                continue
            var = end.children[0]
            if var.name not in VARIABLES and var != who:
                continue
            for atoms in alternatives:
                if var.name in VARIABLES:
                    atoms = [replace(a, var, who) for a in atoms]
                # conditions about nobody unknown can be checked one by one;
                # the rest share unknown people and stand or fall together
                plain = [a for a in atoms if not _names([a])]
                joint = [a for a in atoms if _names([a])]
                values = [yes_no(table, a.fx("question")) for a in plain]
                if False in values:
                    continue
                missing = [a for a, v in zip(plain, values) if v is None]
                if joint and not table.matches(joint, distinct):
                    missing += joint
                loose = sorted(_names(missing))
                words = dict(zip(loose, ["someone", "another person", "a third person"]))
                lines = [say(swap_pronouns(a), words) for a in missing]
                if lines and lines not in out:
                    out.append(lines)
    return out


# -- evaluating and explaining -----------------------------------------------
def truth(table, question):
    """True / False / None for a yes-no question; raises if it is not one."""
    special = ask(table, question)
    if special:
        if special[0] != "value":
            raise ValueError("not a yes-no question")
        return special[1]
    tree = code(normalize(question), ask=table.question)
    if tree is None or not is_question(tree) or tree.name in ("who", "query"):
        raise ValueError("not a yes-no question")
    return yes_no(table, tree)


def _minimal(statements, holds):
    """A smallest-possible-by-deletion subset for which holds(table) is true.

    Tries to drop big chunks first, then single statements.
    """
    seen = {(): Table()}

    def replay(items):
        items = tuple(items)
        n = next(n for n in range(len(items), -1, -1) if items[:n] in seen)
        table = copy.deepcopy(seen[items[:n]])
        for i in range(n, len(items)):
            learn_into(table, items[i])
            seen[items[:i + 1]] = copy.deepcopy(table)
        return table

    kept = list(statements)
    size = max(1, len(kept) // 2)
    while True:
        i = 0
        while i < len(kept):
            trial = kept[:i] + kept[i + size:]
            if holds(replay(trial)):
                kept = trial
            else:
                i += size
        if size == 1:
            return kept
        size //= 2


def support(told, question, value):
    """The statements that are enough to give this answer."""
    return _minimal(told, lambda table: truth(table, question) is value)


def conflict(told, sentence):
    """The earlier statements that a rejected sentence clashes with."""
    def clashes(table):
        reason = learn_into(table, sentence)
        return bool(reason) and "contradicts" in reason

    return _minimal(told, clashes)


# -- what follows ------------------------------------------------------------
def sentences_of(table):
    """The positive facts held, as sentences addressed to the user."""
    out = []
    for fact in table.facts():
        swapped = tuple(swap_pronouns(x) if isinstance(x, TreeNode) else x for x in fact)
        out.append(say_fact(swapped))
    return list(dict.fromkeys(out))


def what_if(table, supposition):
    """(new sentences, None) or (None, reason).  The table is not changed."""
    trial = copy.deepcopy(table)
    before = set(sentences_of(trial))
    supposition = re.sub(r"\bwere\b", "is", supposition)
    reason = learn_into(trial, supposition)
    if reason:
        return None, reason
    return [s for s in sentences_of(trial) if s not in before], None


def suppose_and_ask(table, sentence):
    """"if john were rich, would he be happy?" -> (supposition, question) or None."""
    text = _tidy(sentence)
    m = QUESTION.fullmatch(text) or re.fullmatch(
        r"(?:if|suppose(?: that)?|what if) (.+? were .+?) ((?:would|will) .+)", text)
    if not m or not (sentence.strip().endswith("?") or not text.startswith("if ")):
        return None
    supposed, question = re.sub(r"\bwere\b", "is", m[1]), m[2]
    subject = supposed.split()[0]
    question = re.sub(r"\b(?:he|she)\b", subject, question)
    question = re.sub(r"^(?:would|will) (\S+) be ", r"is \1 ", question)
    question = re.sub(r"^(?:would|will) (\S+) ", r"does \1 ", question)
    return supposed, question
