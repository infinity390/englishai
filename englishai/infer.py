from .base import *
import functools
import itertools
import copy
from .decode import *
from .code import *
from .code import _present
from pathlib import Path

# how much create_node may create
CREATE_NONE = 0   # lookup only (rule conditions)
CREATE_LINK = 1   # may create function values, e.g. i's sister (rule ASSERTs)
CREATE_ALL = 2    # may also create new named entities (statements, questions)
CREATE_PHANTOM = 3  # statements only: "my sister's father" invents a sister if none is known

VARS = ("x", "y", "z", "w")   # rule variables; each ranges over entities
ALL_VARS = VARS + tuple(f"k{i}" for i in range(1, 21))   # every variable name rules may use
NE = "!="         # rel key: ids an entity is known to differ from (hard fact)
SOFT = "~="       # rel key: ids assumed different because of their names (default)


CONTRADICTS = "contradicts what I already know"


class Contradiction(Exception):
    """Raised internally when a rule THROWs or a fact conflicts with another."""


class Condition:
    def __init__(self, expr, true=None, false=None, unknown=None):
        self.expr = expr
        self.true = true or []
        self.false = false or []
        self.unknown = unknown or []

    def __repr__(self):
        return (
            f"Condition("
            f"{self.expr!r}, "
            f"true={self.true!r}, "
            f"false={self.false!r}, "
            f"unknown={self.unknown!r})"
        )


class Taught:
    """A rule the user taught: conditions, conclusions, variables that must differ."""

    def __init__(self, conditions, conclusions, distinct=()):
        self.conditions, self.conclusions = list(conditions), list(conclusions)
        self.distinct = tuple(distinct)


# ---------------------------------------------------------------------------
# Rule language
#
#   FUNCTION name      one-valued link: every x has at most one (mother, father)
#   RELATION name      many-valued link: x may have several (sister, son, ...)
#   FACTIVE name       attitude whose content is true: x knows that P  =>  P
#   ATTITUDE name      attitude that only records what x holds (no truth)
#   ENTAILS a b        x a-s that P  =>  x b-s that P   (know => think)
#   CLOSED name        x names that P, and the rules derive Q from P  =>  x names that Q.
#                      (parsed, but not implemented by the engine yet)
#   lines starting with # are comments
#   HIDDEN a b         predicates that what-questions do not list ("what do i know")
#   DISTINCT a b c     different names, different people, unless a statement
#                      says otherwise
#   IF expr            branches TRUE / FALSE / UNKNOWN
#   ASSERT expr        add a fact           (expr may be "not ...")
#   THROW              contradiction
#   ASK expr           answer template for who-questions
#   ANSWER expr        a result for the enclosing ASK
#
# Blocks may be indented by any consistent amount (1, 2, 4 spaces ...).
# ---------------------------------------------------------------------------
RULES_FILE = Path(__file__).parent / "rules.txt"
RULES = RULES_FILE.read_text(encoding="utf-8")

_DECLARATIONS = ("FUNCTION", "RELATION", "DISTINCT", "FACTIVE", "ATTITUDE", "ENTAILS", "CLOSED", "HIDDEN", "SPEECH")


def parse(s):
    lines = [
        (len(x) - len(x.lstrip()), x.strip())
        for x in s.splitlines()
        if x.strip() and not x.strip().startswith("#")
    ]

    def child_indent(i, parent):
        """Indentation of the child block starting at line i (any depth > parent)."""
        if i < len(lines) and lines[i][0] > parent:
            return lines[i][0]
        return parent + 1

    def parse_block(i, indent):
        result = []
        while i < len(lines):
            level, text = lines[i]
            if level < indent:
                break
            if level > indent:
                raise SyntaxError(f"Unexpected indentation: {text}")
            if text.startswith("IF "):
                expr = text[3:]
                condition = Condition(code(expr), [], [], [])
                i += 1
                branches = {
                    "TRUE": condition.true,
                    "FALSE": condition.false,
                    "UNKNOWN": condition.unknown,
                }
                while i < len(lines):
                    level2, text2 = lines[i]
                    if level2 <= indent:
                        break
                    if text2 not in branches:
                        raise SyntaxError(
                            f"Expected TRUE/FALSE/UNKNOWN, got {text2!r}"
                        )
                    i += 1
                    branch, i = parse_block(i, child_indent(i, level2))
                    branches[text2].extend(branch)
                result.append(condition)
            elif text.startswith("ASK "):
                expr = text[4:]
                i += 1
                children, i = parse_block(i, child_indent(i, level))
                result.append(("ASK", code(expr), children))
            else:
                head, *sentence = text.split(maxsplit=1)
                if head in _DECLARATIONS:
                    result.append((head, sentence[0] if sentence else None))
                elif sentence:
                    result.append((head, code(sentence[0])))
                else:
                    result.append((head, None))
                i += 1
        return result, i

    if not lines:
        return []
    return parse_block(0, lines[0][0])[0]


@functools.lru_cache(maxsize=8)
def _parsed(text):
    """Parsing hundreds of rules is slow and the result never changes: do it once."""
    return parse(text)


def show(x, level=0):
    space = " " * level
    for item in x:
        if isinstance(item, Condition):
            print(space + "IF", item.expr)
            print(space + " TRUE")
            show(item.true, level + 2)
            print(space + " FALSE")
            show(item.false, level + 2)
            print(space + " UNKNOWN")
            show(item.unknown, level + 2)
        elif len(item) == 3:
            head, expr, children = item
            print(space + head, expr)
            show(children, level + 1)
        else:
            head, equation = item
            if equation is None:
                print(space + head)
            else:
                print(space + head, equation)


def id_helper(a, b):
    a = set(a)
    b = set(b)
    a, b = a - b, b - a
    if len(a) == 1 and len(b) == 1:
        return list(a)[0], list(b)[0]
    return None


def collect_id_nodes(node):
    out = []
    if isinstance(node, TreeNode) and node.name == "id":
        out.append(node)
    for child in getattr(node, "children", []):
        out.extend(collect_id_nodes(child))
    return out


def _strip_ids(node):
    """Replace internal d_<id> references by a plain actor so they can be validated."""
    if not isinstance(node, TreeNode):
        return node
    if not node.children and node.name.startswith("d_") and node.name[2:].isdigit():
        return TreeNode("i")
    return TreeNode(node.name, [_strip_ids(c) for c in node.children])


def valid_actor_eq(eq):
    try:
        actor_to_phrase(_strip_ids(eq))
    except Exception:
        return False
    return True


def swap_pronouns(node):
    """Speaker/listener swap: i <-> you (the table stores the user's view)."""
    if not isinstance(node, TreeNode):
        return node
    name = node.name
    if name == "i":
        name = "you"
    elif name == "you":
        name = "i"
    return TreeNode(name, [swap_pronouns(c) for c in node.children])


class TableEntry:
    def __init__(self, entry=None, attr=None, rel=None, know=None, claims=None):
        self.entry = entry if entry else []   # names that refer to this entity
        self.attr = attr if attr else {}      # unary facts / function links
        self.rel = rel if rel else {}         # binary facts: name -> {ids}
        self.know = know if know else {}      # attitude -> nested Table object
        self.claims = claims if claims else {}  # think/say/... -> [statements]

    def add_claim(self, name, prop):
        held = self.claims.setdefault(name, [])
        if prop not in held:
            held.append(prop)

    def __repr__(self):
        line = "+" + "-" * 60 + "+"
        s = line + "\n"
        for key, item in sorted(self.attr.items()):
            s += f"{key} : {item}\n"
        for key, item in sorted(self.rel.items()):
            s += f"{key} -> {sorted(item)}\n"
        for key, sub_table in sorted(self.know.items()):
            s += f"{key} table:\n"
            for sub_line in str(sub_table).splitlines():
                s += f"  {sub_line}\n"
        for key, props in sorted(self.claims.items()):
            s += f"{key} claims: {props}\n"
        s += line + "\n"
        s += "| Entries\n"
        if len(self.entry) == 0:
            s += "|   <empty>\n"
        else:
            for eq in self.entry:
                s += f"|   {eq}\n"
        s += line
        return s


JUDGEMENT_NAMES = ("mistaken", "lying")


def describe(prop):
    """A statement tree as an English clause, from the listener's side."""
    def clause(p):
        c = p.children
        if p.name == "not" and len(c) == 1:
            return "it is not true that " + clause(c[0])
        if len(c) == 2 and c[1].children and p.name in ("think", "know", "say", "hope", "fear"):
            return f"{term_text(c[0])} {_present(p.name, c[0])} that {clause(c[1])}"
        if len(c) == 1:
            return say_fact(("unary", p.name, c[0]))
        if p.name == "equal":
            a, b = c
            if b.children and b.name in ("son", "daughter", "brother", "sister", "mother", "father"):
                return say_fact(("link", b.name, b.children[0], a))
            return say_fact(("equal", a, b))
        return say_fact(("binary", p.name, c[0], c[1]))
    return clause(swap_pronouns(prop))


def _merge_tables(target_table, source_table):
    """Recursively merge a source nested Table into a target nested Table.

    Ids in the two tables may not mean the same thing, so every source id is
    first mapped to a target id (by name where possible) and all links are
    translated through that mapping.
    """
    mapping = {}                                   # source id -> target id
    for src_id, src_ent in source_table.table_entry_list.items():
        target_id = None
        for eq in src_ent.entry:
            resolved = target_table._resolve(eq, CREATE_ALL)
            if resolved:
                target_id = resolved[0]
                break
        if target_id is None:
            if (src_id not in target_table.table_entry_list
                    and src_id not in target_table.alias):
                # nothing clashes: keep the shared id space so d_<id> stays valid
                target_table.table_entry_list[src_id] = TableEntry()
                target_table.curr = max(target_table.curr, src_id + 1)
                target_table._version += 1
                target_id = src_id
            else:
                target_id = target_table.create()
        mapping[src_id] = target_id

    def tr(i):
        i = source_table._find(i)
        if i not in mapping:
            mapping[i] = target_table.create()
        return target_table._find(mapping[i])

    def tent(src_id):
        return target_table.table_entry_list[target_table._find(mapping[src_id])]

    for src_id, src_ent in list(source_table.table_entry_list.items()):
        for eq in src_ent.entry:
            if eq not in tent(src_id).entry:
                tent(src_id).entry.append(eq)
        for k, v in src_ent.attr.items():
            val = tr(v) if k in source_table.functions else v
            cur = tent(src_id).attr.get(k)
            if cur is None:
                tent(src_id).attr[k] = val
            elif k in target_table.functions:
                target_table.equate_id(cur, val)
            elif cur != val:
                raise Contradiction(k)
        for k, targets in src_ent.rel.items():
            tent(src_id).rel.setdefault(k, set()).update(tr(t) for t in targets)
        for k, props in src_ent.claims.items():
            for prop in props:
                tent(src_id).add_claim(k, prop)
        for k, sub_sub in src_ent.know.items():
            ent = tent(src_id)
            if k not in ent.know:
                ent.know[k] = copy.deepcopy(sub_sub)
            else:
                _merge_tables(ent.know[k], sub_sub)
    target_table._propagate()


def _make_nested_table(parent_table):
    """
    Creates an empty nested Table for an attitude.  It holds only what the
    entity was told (or a rule says it knows), plus what the rules derive
    from that.  It is NOT a copy of the world.
    The (immutable) parsed rules are shared with the parent, not re-derived.
    """
    sub_table = Table.__new__(Table)
    for k in Table._SHARED:
        setattr(sub_table, k, getattr(parent_table, k))
    sub_table.table_entry_list = {}
    sub_table.alias = copy.deepcopy(parent_table.alias)
    sub_table.curr = parent_table.curr
    sub_table._version = 0
    sub_table.depth = parent_table.depth + 1
    sub_table.max_depth = parent_table.max_depth
    return sub_table


class Table:
    MAX_ROUNDS = 100
    MAX_DEPTH = 2          # how far RULES may nest "x knows that x knows that ..."
    LIMIT = 5              # how deeply a told statement may nest
    _settled = None        # the last state at which reasoning was complete
    last_error = None      # why the latest context() call returned None

    # attributes derived from the rules; never mutated, so shared between copies
    _SHARED = ("rule", "functions", "relations", "factive", "entails",
               "closed", "speech", "attitudes", "hidden", "distinct_groups", "inference_rules")

    def __init__(self, rules=RULES):
        self.table_entry_list = {}
        self.alias = {}        # merged-away id -> surviving id
        self.curr = 0
        self._version = 0      # bumped whenever entities are created / merged / restored
        self.depth = 0         # nesting level of attitude tables
        self.max_depth = self.MAX_DEPTH

        if isinstance(rules, str):
            self.rule = _parsed(rules)
        else:
            self.rule = rules

        self.functions = self._declared("FUNCTION")
        self.relations = self._declared("RELATION")
        self.factive = self._declared("FACTIVE")
        self.entails = {}                  # attitude -> weaker attitudes it implies
        for r in self.rule:
            if isinstance(r, tuple) and r[0] == "ENTAILS" and r[1]:
                strong, *weak = r[1].split()
                self.entails.setdefault(strong, set()).update(weak)
        mentioned = set(self.entails) | {
            w for ws in self.entails.values() for w in ws
        }
        self.closed = self._declared("CLOSED")
        self.speech = self._declared("SPEECH")
        self.attitudes = (
            self._declared("ATTITUDE") | self.factive | mentioned | self.closed
            | self.speech
        )
        self.hidden = {
            w for r in self.rule
            if isinstance(r, tuple) and r[0] == "HIDDEN" and r[1]
            for w in r[1].split()
        }
        self.distinct_groups = [
            r[1].split()
            for r in self.rule
            if isinstance(r, tuple) and r[0] == "DISTINCT" and r[1]
        ]
        # rules that are run to a fixed point (everything except templates)
        self.inference_rules = [
            (r, self._rule_vars(r), self._needed(r)) for r in self.rule
            if not (isinstance(r, tuple) and r[0] == "ASK") and not (
                isinstance(r, tuple) and r[0] in _DECLARATIONS
            )
        ]

    def __deepcopy__(self, memo):
        new = Table.__new__(Table)
        memo[id(self)] = new
        for k, v in self.__dict__.items():
            setattr(new, k, v if k in self._SHARED else copy.deepcopy(v, memo))
        return new

    def _declared(self, head):
        return {
            r[1].strip()
            for r in self.rule
            if isinstance(r, tuple) and r[0] == head and r[1]
        }

    def _apply_distinct(self):
        """DISTINCT groups: entities with different names are assumed different."""
        for group in self.distinct_groups:
            owners = {}                       # name -> {entity ids}
            for key, ent in self.table_entry_list.items():
                for e in ent.entry:
                    if not e.children and e.name in group:
                        owners.setdefault(e.name, set()).add(key)
            for a, b in itertools.combinations(sorted(owners), 2):
                for p in owners[a]:
                    for q in owners[b]:
                        if p == q:
                            continue          # explicitly said to be the same
                        for u, v in ((p, q), (q, p)):
                            self.table_entry_list[u].rel.setdefault(
                                SOFT, set()
                            ).add(v)

    def _incompatible(self, p, q, seen=None):
        p, q = self._find(p), self._find(q)
        if p == q:
            return False
        seen = seen if seen is not None else set()
        if (p, q) in seen or (q, p) in seen:
            return False
        seen.add((p, q))
        if q in self._targets(p, NE) or q in self._targets(p, SOFT):
            return True
        a, b = self.table_entry_list[p], self.table_entry_list[q]
        for key, val in a.attr.items():
            if key in self.functions:
                other = b.attr.get(key)
                if other is not None and self._incompatible(val, other, seen):
                    return True
            elif b.attr.get(key) not in (None, val):
                return True
        return False

    def _prop_key(self, eq, create=CREATE_NONE):
        is_term = (not eq.children) or (
            eq.name in self.functions and len(eq.children) == 1
        )
        if is_term:
            i = self.create_node(eq, create)
            if i is not None:
                return ("e", self._find(i))
            return ("?", repr(eq))
        keys = [self._prop_key(c, create) for c in eq.children]
        if eq.name == "equal":
            keys.sort(key=repr)
        return (eq.name, tuple(keys))

    def _entailed(self, name):
        out, todo = set(), [name]
        while todo:
            for weaker in self.entails.get(todo.pop(), ()):
                if weaker not in out and weaker != name:
                    out.add(weaker)
                    todo.append(weaker)
        return out

    def _knows(self, ent, name, prop):
        if name not in ent.know:
            return False
        return ent.know[name].question(prop) is True

    def _expr_vars(self, node):
        out = set()
        if not node.children and node.name in ALL_VARS:
            out.add(node.name)
        for c in node.children:
            out |= self._expr_vars(c)
        return out

    def _rule_vars(self, rule):
        found = set()

        def walk(r):
            if isinstance(r, list):
                for item in r:
                    walk(item)
            elif isinstance(r, Condition):
                found.update(self._expr_vars(r.expr))
                walk(r.true)
                walk(r.false)
                walk(r.unknown)
            elif isinstance(r, tuple):
                for part in r[1:]:
                    if isinstance(part, list):
                        walk(part)
                    elif isinstance(part, TreeNode):
                        found.update(self._expr_vars(part))

        walk(rule)
        return [v for v in ALL_VARS if v in found]

    def _has_free_var(self, node):
        return bool(self._expr_vars(node))

    def _term_for(self, i, seen=()):
        """A name or function term (e.g. father(you)) that denotes entity i, or None."""
        i = self._find(i)
        ent = self.table_entry_list.get(i)
        if ent is None or i in seen:
            return None
        if ent.entry:
            return ent.entry[0]
        for j, owner in self.table_entry_list.items():
            for key, val in owner.attr.items():
                if key in self.functions and self._find(val) == i:
                    inner = self._term_for(j, seen + (i,))
                    if inner is not None:
                        return TreeNode(key, [inner])
        return None

    def _ensure(self, i):
        i = self._find(i)
        if i not in self.table_entry_list:
            self.table_entry_list[i] = TableEntry()
            self.curr = max(self.curr, i + 1)
            self._version += 1
        return i

    def _named(self, node):
        """Replace d_<id> leaves by a name or function term denoting the entity.

        Nested attitude tables have their own id space, so a proposition that
        is moved into one must refer to entities by name ("mary") or by a path
        from a named entity ("father(you)"), not by parent id.  Entities with
        no such description keep their d_<id>.
        """
        if not isinstance(node, TreeNode):
            return node
        if not node.children and node.name.startswith("d_") and node.name[2:].isdigit():
            term = self._term_for(int(node.name[2:]))
            return term if term is not None else node
        return TreeNode(node.name, [self._named(c) for c in node.children])

    def _terms_of(self, i, depth=2):
        """Every way to refer to entity i: names, function paths, and
        relation paths such as sister(i) when i is one of the owner's sisters.
        """
        i = self._find(i)
        ent = self.table_entry_list.get(i)
        if ent is None:
            return []
        out = list(ent.entry)
        if depth > 0:
            for j, owner in sorted(self.table_entry_list.items()):
                j = self._find(j)
                if j == i:
                    continue

                # One-valued paths, e.g. father(i).
                for key, val in sorted(owner.attr.items()):
                    if key in self.functions and self._find(val) == i:
                        for t in self._terms_of(j, depth - 1):
                            node = TreeNode(key, [t])
                            if node not in out:
                                out.append(node)

                # Many-valued paths, e.g. sister(i).  These are important
                # when an attitude table must recognize a person by a
                # relationship already known in the outer world.
                for key, targets in sorted(owner.rel.items()):
                    if key not in self.relations:
                        continue
                    if i in {self._find(target) for target in targets}:
                        for t in self._terms_of(j, depth - 1):
                            node = TreeNode(key, [t])
                            if node not in out:
                                out.append(node)
        return out

    def _sync_refs(self, sub):
        """Carry identities the world knows into an attitude table.

        A person mentioned in an attitude may also be known in the world
        through a name, a function path (father(i)), or a relation path
        (sister(i)).  The nested table has its own ids, so synchronize those
        references without treating the identity links as wanted facts.
        """
        if sub.depth != self.depth + 1:
            return
        for i in list(sub.table_entry_list):
            if i not in sub.table_entry_list:
                continue
            path = sub._term_for(i)
            if path is None:
                continue
            wid = self.create_node(path, CREATE_NONE)
            if wid is None:
                continue
            for term in self._terms_of(wid):
                if term == path:
                    continue
                if term.children:
                    root = term
                    while root.children:
                        root = root.children[0]
                    if sub.create_node(root, CREATE_NONE) is None:
                        continue  # the attitude table knows nothing about that owner

                try:
                    if sub._is_rel(term):
                        # For a relation path, create the relationship in the
                        # nested table and attach the already-known person to it.
                        # _assert_expr handles "person = sister(owner)".
                        sub._assert_expr(
                            TreeNode("equal", [path, term]),
                            True,
                            CREATE_LINK,
                        )
                    else:
                        a = sub.create_node(path, CREATE_ALL)
                        b = sub.create_node(term, CREATE_ALL)
                        if a is not None and b is not None:
                            sub.equate_id(a, b)
                except Contradiction:
                    pass

    # ------------------------------------------------------------------
    # facts and what/who questions
    # ------------------------------------------------------------------
    def facts(self):
        """Positive facts of this table as tuples (kind, ...terms), unnamed
        things skipped, hidden predicates left out."""
        out = []

        def add(f):
            if f not in out:
                out.append(f)

        for i, ent in sorted(self.table_entry_list.items()):
            t = self._term_for(i)
            if t is None:
                continue
            for other in ent.entry[1:]:
                add(("equal", ent.entry[0], other))
            for key, val in sorted(ent.attr.items()):
                if key in self.functions:
                    tt = self._term_for(self._find(val))
                    if tt is not None and tt != TreeNode(key, [t]):
                        add(("link", key, t, tt))
                elif val == "true" and key not in self.hidden:
                    add(("unary", key, t))
            for key, targets in sorted(ent.rel.items()):
                if key == SOFT or key.startswith("!"):
                    continue
                for j in sorted({self._find(x) for x in targets}):
                    tj = self._term_for(j)
                    if tj is None:
                        continue
                    if key in self.relations:
                        if not contain(t, tj):
                            add(("link", key, t, tj))
                    elif key not in self.hidden:
                        add(("binary", key, t, tj))
        return out

    def minds(self):
        """Sentences for what each person thinks, knows, says ..., and does not."""
        out = []
        for i, ent in sorted(self.table_entry_list.items()):
            term = self._term_for(i)
            if term is None:
                continue
            who = swap_pronouns(term)
            for key, props in sorted(ent.claims.items()):
                if key.startswith("!"):
                    aux = "do" if who.name in ("i", "you") and not who.children else "does"
                    for p in props:
                        if key == "!want" and len(p.children) == 1:
                            wish = describe(p).replace(f"{term_text(who)} is ", "to be ", 1)
                            out.append(f"{term_text(who)} {aux} not want {wish}")
                        else:
                            link = "it to be true that" if key == "!want" else "that"
                            out.append(f"{term_text(who)} {aux} not {key[1:]} {link} {describe(p)}")
                else:
                    query = TreeNode(key, [term, TreeNode("what")])
                    out += self._query(query) or []
        return list(dict.fromkeys(out))

    def _holder_facts(self, att, holder):
        """Facts an entity holds under an attitude (None if nothing is known)."""
        if holder.name == "you" and not holder.children and att != "want":
            # what i was told, plus what i was told that i think
            who = self.create_node(holder, CREATE_NONE)
            sub = None if who is None else self.table_entry_list[self._find(who)].know.get(att)
            if sub is None:
                return self.facts()
            mine = sub.facts()
            return mine + [f for f in self.facts() if f not in mine and not (
                f[0] == "unary" and sub.question(TreeNode(f[1], [f[2]])) is False)]
        who = self.create_node(holder, CREATE_NONE)
        if who is None:
            return None
        sub = self.table_entry_list[self._find(who)].know.get(att)
        if sub is None:
            return None
        self._sync_refs(sub)
        facts = sub.facts()
        if att == "want":
            # identities copied in from the world are not things that are wanted
            world = self.facts()
            facts = [f for f in facts
                     if not (f[0] in ("link", "equal") and f in world)]
        return facts

    def _query(self, pattern):
        """query(know(i,what)) -> sentences; query(kill(who,mary)) -> terms."""
        snap = self._snapshot()
        try:
            self._propagate()
            if (pattern.name in JUDGEMENT_NAMES and len(pattern.children) == 2):
                holder = pattern.children[0]
                return [describe(p) for p in self._judge(pattern.name, holder)[1]]
            if pattern.name in self.speech and pattern.children[1] == TreeNode("what"):
                holder = pattern.children[0]
                who = self.create_node(holder, CREATE_NONE)
                if who is None:
                    return []
                said = self.table_entry_list[self._find(who)].claims.get(pattern.name, [])
                h = swap_pronouns(holder)
                return [f"{term_text(h)} {_present(pattern.name, h)} that {describe(p)}"
                        for p in said]
            if (pattern.name in self.attitudes and len(pattern.children) == 2
                    and pattern.children[1] == TreeNode("what")):
                holder = pattern.children[0]
                facts = self._holder_facts(pattern.name, holder) or []
                h = swap_pronouns(holder)
                out = []
                for f in facts:
                    sentence = say_attitude(
                        pattern.name, h, tuple(swap_pronouns(x) if isinstance(x, TreeNode) else x for x in f)
                    )
                    if sentence not in out:
                        out.append(sentence)
                return out
            answers = []
            for i in sorted(self.table_entry_list):
                term = self._term_for(i)
                if term is None:
                    continue
                bound = replace(pattern, TreeNode("who"), TreeNode(f"d_{i}"))
                if self.question(bound) is True:
                    text = term_text(swap_pronouns(term))
                    if text not in answers:
                        answers.append(text)
            return answers
        except Contradiction:
            return None
        finally:
            self._restore(snap)

    def _judge(self, name, holder):
        """Compare what someone holds with reality.

        mistaken: something they think is false in the world.
        lying:    something they say is false according to what they think.
        Returns (True / False / None, [the offending statements]).
        """
        snap = self._snapshot()
        try:
            self._propagate()
            who = self.create_node(holder, CREATE_NONE)
            if who is None:
                return None, []
            ent = self.table_entry_list[self._find(who)]
            if name == "mistaken":
                props = list(ent.claims.get("think", []))
                values = [self.question(p) for p in props]
            else:
                props = [p for s in sorted(self.speech) for p in ent.claims.get(s, [])]
                mind = ent.know.get("think")
                if mind is not None:
                    self._sync_refs(mind)
                values = [None if mind is None else mind.question(self._named(p))
                          for p in props]
            bad = [p for p, v in zip(props, values) if v is False]
            if bad:
                return True, bad
            if props and all(v is True for v in values):
                return False, []
            return None, []
        except Contradiction:
            return None, []
        finally:
            self._restore(snap)

    def _is_rel(self, node):
        return node.name in self.relations and len(node.children) == 1

    def _split_rel(self, eq):
        l, r = eq.children
        if self._is_rel(l) and not self._is_rel(r):
            return r, l
        if self._is_rel(r) and not self._is_rel(l):
            return l, r
        return None

    # ------------------------------------------------------------------
    # state
    # ------------------------------------------------------------------
    def _snapshot(self):
        return copy.deepcopy(
            (self.table_entry_list, self.alias, self.curr)
        )

    def _restore(self, snap):
        self.table_entry_list, self.alias, self.curr = snap
        self._version += 1

    def copy_table(self, other):
        self._restore(other._snapshot())
        self.max_depth = other.max_depth

    def _consistent(self, fn):
        # Note: if fn() merely returns False (fact not representable) this still
        # counts as consistent; _refute relies on that to answer "unknown"
        # rather than a wrong True/False.
        snap = self._snapshot()
        try:
            fn()
            self._propagate()
            return True
        except Contradiction:
            return False
        finally:
            self._restore(snap)

    # ------------------------------------------------------------------
    # entities
    # ------------------------------------------------------------------
    def create(self):
        i = self.curr
        self.table_entry_list[i] = TableEntry()
        self.curr += 1
        self._version += 1
        return i

    def _find(self, i):
        while i in self.alias:
            i = self.alias[i]
        return i

    def find_id(self, n):
        n = self._find(n)
        if n not in self.table_entry_list:
            return []
        return list(self.table_entry_list[n].entry)

    def _targets(self, a, name):
        ent = self.table_entry_list[self._find(a)]
        return {self._find(i) for i in ent.rel.get(name, ())}

    def _resolve(self, node, create=CREATE_NONE, top=True):
        if (node.name.startswith("d_") and not node.children
                and node.name[2:].isdigit()):
            i = self._find(int(node.name[2:]))
            if i not in self.table_entry_list:
                # id from another table (e.g. a nested attitude table)
                if create < CREATE_LINK:
                    return []
                self.table_entry_list[i] = TableEntry()
                self.curr = max(self.curr, i + 1)
                self._version += 1
            return [i]
        if not node.children:
            for key, ent in self.table_entry_list.items():
                if node in ent.entry:
                    return [key]
            if create < CREATE_ALL:
                return []
            out = self.create()
            self.table_entry_list[out].entry.append(node)
            return [out]
        if len(node.children) != 1:
            return []
        owners = self._resolve(node.children[0], create, top=False)
        if node.name in self.functions:
            out = []
            for owner in owners:
                ent = self.table_entry_list[self._find(owner)]
                if node.name in ent.attr:
                    out.append(self._find(ent.attr[node.name]))
                elif create >= CREATE_LINK and len(owners) == 1:
                    new = self.create()
                    ent.attr[node.name] = new
                    out.append(new)
            return list(dict.fromkeys(out))
        if node.name in self.relations:
            out = []
            for owner in owners:
                out.extend(sorted(self._targets(owner, node.name)))
            out = list(dict.fromkeys(out))
            if not out and not top and create >= CREATE_PHANTOM and len(owners) == 1:
                new = self.create()
                self.table_entry_list[self._find(owners[0])].rel.setdefault(
                    node.name, set()
                ).add(new)
                out = [new]
            return out
        return []

    def create_node(self, node, create=CREATE_NONE):
        ids = self._resolve(node, create, top=False)
        return ids[0] if len(ids) == 1 else None

    def equate_id(self, a, b, explicit=False):
        a, b = self._find(a), self._find(b)
        if a == b:
            return a
        if b in self._targets(a, NE):
            raise Contradiction("known to be different")
        if not explicit and b in self._targets(a, SOFT):
            raise Contradiction("assumed different (different names)")
        keep, drop = min(a, b), max(a, b)
        self._version += 1
        q = self.table_entry_list.pop(drop)
        self.alias[drop] = keep

        p = self.table_entry_list[keep]
        for e in q.entry:
            if e not in p.entry:
                p.entry.append(e)
        for name, targets in q.rel.items():
            p.rel.setdefault(name, set()).update(targets)
        for name, props in q.claims.items():
            for prop in props:
                p.add_claim(name, prop)
        for name, sub_q in q.know.items():
            if name not in p.know:
                p.know[name] = copy.deepcopy(sub_q)
            else:
                _merge_tables(p.know[name], sub_q)

        for key, val in q.attr.items():
            keep = self._find(keep)
            p = self.table_entry_list[keep]
            if key not in p.attr:
                p.attr[key] = val
            elif key in self.functions:
                self.equate_id(p.attr[key], val)
            elif p.attr[key] != val:
                raise Contradiction(key)

        keep = self._find(keep)
        if keep in self._targets(keep, NE):
            raise Contradiction("known to be different")
        soft = self.table_entry_list[keep].rel.get(SOFT)
        if soft:
            soft -= {i for i in soft if self._find(i) == keep}
        return keep

    # ------------------------------------------------------------------
    # facts
    # ------------------------------------------------------------------
    def _set_attr(self, name, node, val):
        attr = self.table_entry_list[self._find(node)].attr
        cur = attr.get(name)
        if cur is not None and cur != val:
            raise Contradiction(name)
        attr[name] = val

    def _wellformed(self, eq):
        if eq.name == "not" and len(eq.children) == 1:
            return self._wellformed(eq.children[0])
        if eq.name in self.attitudes and len(eq.children) == 2:
            return (
                valid_actor_eq(eq.children[0])
                and self._wellformed(eq.children[1])
            )
        return (
            len(eq.children) in (1, 2)
            and all(valid_actor_eq(c) for c in eq.children)
        )

    def _assert_expr(self, eq, positive=True, create=CREATE_LINK):
        if eq.name == "not" and len(eq.children) == 1:
            return self._assert_expr(eq.children[0], not positive, create)

        if eq.name in self.attitudes and len(eq.children) == 2:
            if not positive:
                return self._deny(eq, create)
            who = self.create_node(eq.children[0], create)
            if who is None:
                return False
            prop = eq.children[1]
            holder = self.table_entry_list[self._find(who)]
            names = [eq.name] + sorted(self._entailed(eq.name))
            if any(self._named(prop) in holder.claims.get("!" + n, []) for n in names):
                raise Contradiction("it was denied earlier")
            if eq.name in self.speech:
                # only record it: people may say false or contradictory things
                self.table_entry_list[self._find(who)].add_claim(eq.name, self._named(prop))
                return True
            if eq.name in self.factive:
                if not self._assert_expr(prop, True, create):
                    return False
            if self.depth >= self.max_depth:
                return True          # too deeply nested: stop (avoids endless know-that-know-that)
            prop = self._named(prop)
            ent = self.table_entry_list[self._find(who)]
            for name in [eq.name] + sorted(self._entailed(eq.name)):
                if name not in ent.know:
                    ent.know[name] = _make_nested_table(self)
                if not ent.know[name].context(prop):
                    if ent.know[name].last_error == CONTRADICTS:
                        raise Contradiction(
                            f"belief:{term_text(swap_pronouns(eq.children[0]))}:{name}")
                    return False
                ent.add_claim(name, prop)
                self._sync_refs(ent.know[name])
                # what was just learnt must not imply something denied earlier
                if any(ent.know[name].question(d) is True
                       for d in ent.claims.get("!" + name, [])):
                    raise Contradiction("it was denied earlier")
            return True

        if eq.name == "equal" and len(eq.children) == 2:
            if self._is_rel(eq.children[0]) or self._is_rel(eq.children[1]):
                sp = self._split_rel(eq)
                if sp is None:
                    return False
                ent, term = sp
                x = self.create_node(ent, create)
                owner = self.create_node(term.children[0], create)
                if x is None or owner is None:
                    return False
                key = term.name if positive else "!" + term.name
                self.table_entry_list[self._find(owner)].rel.setdefault(
                    key, set()
                ).add(self._find(x))
                return True
            p = self.create_node(eq.children[0], create)
            q = self.create_node(eq.children[1], create)
            if p is None or q is None:
                return False
            p, q = self._find(p), self._find(q)
            if positive:
                self.equate_id(p, q, explicit=(create >= CREATE_ALL))
                return True
            if p == q:
                raise Contradiction("same entity asserted different")
            self.table_entry_list[p].rel.setdefault(NE, set()).add(q)
            self.table_entry_list[q].rel.setdefault(NE, set()).add(p)
            return True

        if len(eq.children) == 1:
            n = self.create_node(eq.children[0], create)
            if n is None:
                return False
            self._set_attr(eq.name, n, "true" if positive else "false")
            return True

        if len(eq.children) == 2:
            a = self.create_node(eq.children[0], create)
            b = self.create_node(eq.children[1], create)
            if a is None or b is None:
                return False
            key = eq.name if positive else "!" + eq.name
            self.table_entry_list[self._find(a)].rel.setdefault(
                key, set()
            ).add(self._find(b))
            return True

        return False

    def _deny(self, eq, create):
        """"x does not think / know / say that P": remember the denial."""
        who = self.create_node(eq.children[0], create)
        if who is None:
            return False
        ent = self.table_entry_list[self._find(who)]
        prop = self._named(eq.children[1])
        if eq.name in self.speech:
            held = prop in ent.claims.get(eq.name, [])
        else:
            held = eq.name in ent.know and ent.know[eq.name].question(prop) is True
        if held:
            raise Contradiction("it was stated earlier")
        ent.add_claim("!" + eq.name, prop)
        return True

    def _eval(self, eq, create=CREATE_NONE):
        if eq.name == "not" and len(eq.children) == 1:
            v = self._eval(eq.children[0], create)
            return None if v is None else (not v)

        if eq.name in self.attitudes and len(eq.children) == 2:
            who = self.create_node(eq.children[0], create)
            if who is None:
                return None
            ent = self.table_entry_list[self._find(who)]
            # denying "think" also denies "know", which would imply it
            if any(self._named(eq.children[1]) in ent.claims.get("!" + n, [])
                   for n in [eq.name, *self._entailed(eq.name)]):
                return False
            if eq.name in self.speech:
                said = self._named(eq.children[1]) in ent.claims.get(eq.name, [])
                return True if said else None
            if eq.name not in ent.know:
                return None
            sub = ent.know[eq.name]
            self._sync_refs(sub)
            return sub.question(self._named(eq.children[1]))

        if eq.name == "equal" and len(eq.children) == 2:
            if self._is_rel(eq.children[0]) or self._is_rel(eq.children[1]):
                sp = self._split_rel(eq)
                if sp is None:
                    return None
                ent, term = sp
                x = self.create_node(ent, create)
                owners = self._resolve(term.children[0], create)
                if x is None or not owners:
                    return None
                x = self._find(x)
                if any(x in self._targets(o, term.name) for o in owners):
                    return True
                if all(x in self._targets(o, "!" + term.name) for o in owners):
                    return False
                return None
            p = self.create_node(eq.children[0], create)
            q = self.create_node(eq.children[1], create)
            if p is None or q is None:
                return None
            p, q = self._find(p), self._find(q)
            if p == q:
                return True
            if self._incompatible(p, q):
                return False
            return None

        if len(eq.children) == 1:
            n = self.create_node(eq.children[0], create)
            if n is None:
                return None
            val = self.table_entry_list[self._find(n)].attr.get(eq.name)
            if val == "true":
                return True
            if val == "false":
                return False
            return None

        if len(eq.children) == 2:
            a = self.create_node(eq.children[0], create)
            b = self.create_node(eq.children[1], create)
            if a is None or b is None:
                return None
            if self._find(b) in self._targets(a, eq.name):
                return True
            return False if self._find(b) in self._targets(a, "!" + eq.name) else None

        return None

    # ------------------------------------------------------------------
    # rule engine
    # ------------------------------------------------------------------
    def _bind(self, eq, env):
        if not eq.children:
            return TreeNode(f"d_{env[eq.name]}") if eq.name in env else eq
        return TreeNode(eq.name, [self._bind(c, env) for c in eq.children])

    def _answers(self, body, env):
        body_vars = self._expr_vars(body)
        used = [v for v in ALL_VARS if v in env and v in body_vars]
        lists = [self.find_id(env[v]) or [None] for v in used]
        out = []
        for combo in itertools.product(*lists):
            item = body
            for var, name in zip(used, combo):
                if name is not None:
                    item = replace(item, TreeNode(var), name)
            out.append(item)
        return out

    def process_rule(self, rule, env=None, answers=None):
        env = env or {}
        if isinstance(rule, list):
            for item in rule:
                self.process_rule(item, env, answers)
        elif isinstance(rule, Condition):
            v = self._eval(self._bind(rule.expr, env))
            if v is True:
                branch = rule.true
            elif v is False:
                branch = rule.false
            else:
                branch = rule.unknown
            self.process_rule(branch, env, answers)
        elif isinstance(rule, tuple):
            head = rule[0]
            if head == "ASK":
                self.process_rule(rule[2], env, answers)
            elif head == "ANSWER":
                if answers is not None and rule[1] is not None:
                    answers.extend(self._answers(rule[1], env))
            elif head == "THROW":
                raise Contradiction("THROW")
            elif head == "ASSERT":
                self._assert_expr(
                    self._bind(rule[1], env), True, CREATE_LINK
                )

    def _needed(self, rule):
        """The facts a TRUE-only rule tests for, e.g. {"uncle", "son"}.
        Empty means: always run it."""
        if not (isinstance(rule, Condition) and not rule.false and not rule.unknown):
            return frozenset()
        names = set()

        def walk(node):
            if node.name == "not" or (node.name in self.attitudes and len(node.children) == 2):
                return False          # beliefs are not kept in attr / rel
            if node.children and node.name != "equal":
                names.add(node.name)
            return all(walk(c) for c in node.children)

        return frozenset(names) if walk(rule.expr) else frozenset()

    def _candidates(self, rule, ids):
        """Which entities can possibly make this rule's condition true?

        Narrows each variable using the facts already held, so a rule such as
        "IF x is a dog" only visits dogs.  It only ever removes bindings for
        which the outermost condition could not be True.
        """
        if not (isinstance(rule, Condition) and not rule.false and not rule.unknown):
            return frozenset()
        names = set()

        def walk(node):
            if node.name == "not" or (node.name in self.attitudes and len(node.children) == 2):
                return False          # beliefs are not kept in attr / rel
            if node.children and node.name != "equal":
                names.add(node.name)
            return all(walk(c) for c in node.children)

        return frozenset(names) if walk(rule.expr) else frozenset()

    def _candidates(self, rule, ids):
        """Which entities can possibly make this rule's condition true?

        Narrows each variable using the facts already held, so a rule such as
        "IF x is a dog" only visits dogs.  It only ever removes bindings for
        which the outermost condition could not be True.
        """
        if isinstance(rule, Taught):       # every condition in the chain narrows
            pools, node = {}, rule
            while isinstance(node, Condition):
                for var, found in self._candidates(
                        Condition(node.expr, node.true), ids).items():
                    pools[var] = [i for i in pools.get(var, found) if i in found]
                node = node.true[0] if node.true else None
            return pools
        if not (isinstance(rule, Condition) and not rule.false and not rule.unknown):
            return {}
        expr = rule.expr
        live = [(i, self.table_entry_list[i]) for i in ids if i in self.table_entry_list]

        def is_var(n):
            return not n.children and n.name in ALL_VARS

        pools = {}
        if expr.name == "equal" and len(expr.children) == 2:
            split = self._split_rel(expr)
            if split:
                member, term = split
                owner, key = term.children[0], term.name
                holders = [(i, e) for i, e in live if e.rel.get(key)]
                if is_var(owner):
                    pools[owner.name] = [i for i, _ in holders]
                if is_var(member):
                    found = {self._find(t) for _, e in holders for t in e.rel[key]}
                    pools[member.name] = [i for i in ids if i in found]
            else:
                for side in expr.children:        # x's father needs an x with one
                    if (side.name in self.functions and len(side.children) == 1
                            and is_var(side.children[0])):
                        pools[side.children[0].name] = [
                            i for i, e in live if side.name in e.attr]
                for a, b in (expr.children, expr.children[::-1]):
                    if is_var(a) and not b.children and not is_var(b):
                        pools[a.name] = self._resolve(b)
        elif expr.name != "not" and expr.name not in self.attitudes:
            if len(expr.children) == 1 and is_var(expr.children[0]):
                pools[expr.children[0].name] = [
                    i for i, e in live if e.attr.get(expr.name) == "true"]
            elif len(expr.children) == 2 and is_var(expr.children[0]):
                pools[expr.children[0].name] = [
                    i for i, e in live if e.rel.get(expr.name)]
        return pools

    def solve(self, conditions, distinct=()):
        """Every way to fill the variables so that all conditions are True.

        A join: the condition with the fewest unfilled variables goes next, and
        a partial answer that fails is never extended.
        """
        ids = list(self.table_entry_list)
        found = []

        def extend(env, left):
            if not left:
                found.append(env)
                return
            expr = min(left, key=lambda c: len(self._expr_vars(c) - set(env)))
            rest = [c for c in left if c is not expr]
            free = sorted(self._expr_vars(expr) - set(env))
            bound = self._bind(expr, env)
            pools = self._candidates(Condition(bound, [True]), ids) if free else {}
            for combo in itertools.product(*(pools.get(v, ids) for v in free)):
                new = {**env, **dict(zip(free, combo))}
                if any(a in new and b in new and self._find(new[a]) == self._find(new[b])
                       for a, b in distinct):
                    continue
                if self._eval(self._bind(expr, new)) is True:
                    extend(new, rest)

        extend({}, list(conditions))
        return found

    def matches(self, conditions, distinct=()):
        """solve() after reasoning; each answer is {variable: term or None}."""
        snap = self._snapshot()
        try:
            self._propagate()
            out = []
            for env in self.solve(conditions, distinct):
                named = {v: self._term_for(i) or next(iter(self._terms_of(i)), None)
                         for v, i in env.items()}
                if named not in out:
                    out.append(named)
            return out
        except (Contradiction, RuntimeError):
            return []
        finally:
            self._restore(snap)

    def add_rule(self, alternatives, conclusions, distinct=()):
        """Learn "if (any one list of conditions) then (all conclusions)".

        Returns True, or False if it contradicts the facts held (nothing changes).
        """
        rules = [(Taught(c, conclusions, distinct), [], frozenset()) for c in alternatives]
        snap, old = self._snapshot(), self.inference_rules
        try:
            trees = [t for c in alternatives for t in c] + list(conclusions)
            while trees:                       # named people must exist
                node = trees.pop()
                trees.extend(node.children)
                if not node.children and node.name in NAMES | {"i", "you"}:
                    self.create_node(node, CREATE_ALL)
            # a new list: copies of this table (for undo) keep the old one
            self.inference_rules = old + rules
            self._propagate()
            return True
        except (Contradiction, RuntimeError):
            self.inference_rules = old
            self._restore(snap)
            return False

    def _present_keys(self):
        keys = set()
        for ent in self.table_entry_list.values():
            # a denied fact ("false") can never satisfy a rule condition
            keys.update(k for k, v in ent.attr.items() if v != "false")
            keys.update(ent.rel)
        return keys

    def _signature(self):
        return str(self)

    def _propagate(self):
        # NOTE: product(ids, repeat=len(variables)) grows as n**k, so rules
        # with many variables get slow on large tables.
        settled = (self._signature(), self.max_depth, id(self.inference_rules))
        if settled == self._settled:
            return
        for _ in range(self.MAX_ROUNDS):
            self._apply_distinct()
            before = self._signature()
            ids = list(self.table_entry_list.keys())
            present = self._present_keys()   # later additions run next round
            for rule, variables, needed in self.inference_rules:
                if not needed <= present:
                    continue
                if isinstance(rule, Taught):
                    for env in self.solve(rule.conditions, rule.distinct):
                        for conclusion in rule.conclusions:
                            if all(i in self.table_entry_list for i in map(self._find, env.values())):
                                self._assert_expr(self._bind(conclusion, env), True, CREATE_LINK)
                    continue
                pools, node = {}, rule
                while variables and isinstance(node, Condition):
                    for var, some in self._candidates(node, ids).items():
                        pools[var] = [i for i in pools.get(var, some) if i in some]
                    # only a lone nested test can be used: other actions need all x
                    node = node.true[0] if len(node.true) == 1 else None
                for combo in itertools.product(*(pools.get(v, ids) for v in variables)):
                    if any(i not in self.table_entry_list for i in combo):
                        continue
                    self.process_rule(rule, dict(zip(variables, combo)))
            if self._signature() == before:
                self._check_negations()
                self._settled = (before, self.max_depth, id(self.inference_rules))
                return
        raise RuntimeError("rules did not reach a fixed point")

    def _check_negations(self):
        """A link stored both as true and as "!link" is a contradiction."""
        for i, ent in self.table_entry_list.items():
            for key, targets in ent.rel.items():
                if key.startswith("!") and key != NE:
                    denied = {self._find(t) for t in targets}
                    if denied & self._targets(i, key[1:]):
                        raise Contradiction(key)

    def process_all_rule(self):
        snap = self._snapshot()
        try:
            self._propagate()
            return []
        except Contradiction:
            self._restore(snap)
            return None

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------
    def _nesting(self, eq):
        deeper = max((self._nesting(c) for c in eq.children), default=0)
        return deeper + (eq.name in self.attitudes and len(eq.children) == 2)

    def context(self, eq):
        self.last_error = None
        if not self._wellformed(eq):
            self.last_error = "not a statement I can store"
            return None
        depth = self._nesting(eq)
        if depth > self.LIMIT:
            self.last_error = f"that is nested too deeply (at most {self.LIMIT} levels)"
            return None
        snap = self._snapshot()
        self.max_depth = max(self.max_depth, depth)
        try:
            if not self._assert_expr(eq, True, CREATE_PHANTOM):
                self.last_error = "not supported, or unclear who is meant"
            else:
                self._propagate()
                return True
        except Contradiction as e:
            self.last_error = CONTRADICTS
            if str(e).startswith("belief:"):
                _, holder, att = str(e).split(":", 2)
                verb = att if holder in ("i", "you") else att + "s"
                self.last_error = f"it contradicts what {holder} already {verb}"
        except RuntimeError:
            self.last_error = "the rules did not settle"
        self._restore(snap)
        return None

    def question(self, eq):
        if eq.name == "query":
            return self._query(eq.children[0])
        if eq.name == "question":
            eq = eq.children[0]
        if eq.name in JUDGEMENT_NAMES and len(eq.children) == 1:
            return self._judge(eq.name, eq.children[0])[0]
        if not self._wellformed(eq):
            return None
        snap = self._snapshot()
        try:
            return self._decide(eq)
        except Contradiction:
            return None
        finally:
            self._restore(snap)

    def _decide(self, eq):
        self._propagate()
        self._eval(eq, CREATE_ALL)
        self._propagate()
        v = self._eval(eq, CREATE_ALL)
        if v is not None:
            return v
        return self._refute(eq)

    def _refute(self, eq):
        if eq.name == "not" and len(eq.children) == 1:
            r = self._refute(eq.children[0])
            return None if r is None else (not r)

        can_true = self._consistent(
            lambda: self._assert_expr(eq, True, CREATE_ALL)
        )
        can_false = self._consistent(
            lambda: self._assert_expr(eq, False, CREATE_ALL)
        )
        if can_true and not can_false:
            return True
        if can_false and not can_true:
            return False
        return None

    def ask(self, eq):
        if eq.name == "question":
            return self.question(eq)
        if eq.name == "query":
            return self._query(eq.children[0])
        if eq.name != "who" or not eq.children:
            return None
        snap = self._snapshot()
        try:
            self._propagate()
            target = eq.children[0]
            if self._is_rel(target):
                owners = self._resolve(target.children[0], CREATE_ALL)
                if not owners:
                    return None
                self._propagate()
                outs = sorted({
                    m
                    for o in owners
                    for m in self._targets(self._find(o), target.name)
                })
            else:
                out = self.create_node(target, CREATE_ALL)
                if out is None:
                    return None
                self._propagate()
                outs = [self._find(out)]
            answers = []
            ids = list(self.table_entry_list.keys())
            for out in outs:
                for rule in self.rule:
                    if (
                        isinstance(rule, tuple)
                        and rule[0] == "ASK"
                        and rule[1].name == "who"
                    ):
                        others = [v for v in self._rule_vars(rule) if v != "x"]
                        for combo in itertools.product(ids, repeat=len(others)):
                            env = {"x": out, **dict(zip(others, combo))}
                            self.process_rule(rule, env, answers)
            phrases = []
            for item in answers:
                if self._has_free_var(item) or not var_in_eq(item):
                    continue
                item = swap_pronouns(item)
                try:
                    p = actor_to_phrase(item)
                except Exception:
                    continue
                if p not in phrases:
                    phrases.append(p)
            return phrases
        except Contradiction:
            return None
        finally:
            self._restore(snap)

    def __repr__(self):
        s = []
        if self.alias:
            s.append(f"alias {sorted(self.alias.items())}")
        for key, item in sorted(self.table_entry_list.items()):
            s.append(f"id {key}")
            s.append(str(item))
            s.append("")
        return "\n".join(s)
