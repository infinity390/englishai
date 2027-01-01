# englishai

A small Python library that reads simple English statements, remembers what they mean, and answers questions about them. It uses parsing and logical rules, not machine learning, and needs only the standard library.

It keeps apart what is **true**, what someone **thinks** and what someone **says**, so it can tell when a person is mistaken or lying.

## Setup

There is nothing to install with pip. Keep the `englishai` folder next to your script, or start Python in the folder that contains it.

```
myproject/
├── main.py
└── englishai/
```

If another copy of `englishai` is installed in `site-packages`, check which one you are running:

```python
import englishai
print(englishai.__file__)
```

## Quick start

```python
import englishai

print(englishai.answer("""mary is john's mother

is john mary's son
who is mary"""))
```

Output:

```
True
mary is john's mother
```

## Chatbot

```python
englishai.chatbot()
```

```
you> I am John.
bot> okay.
you> I am your father.
bot> okay.
you> Who am I?
bot> you are john and my father
```

In what you type, "i" means you and "you" means the program.

| Command | What it does |
|---|---|
| `help` | Show examples |
| `memory` | Show what you told it and the facts it holds |
| `undo` | Forget the last accepted statement |
| `reset` | Forget everything |
| `bye` | Leave (`exit` and `quit` also work) |

## The `answer` function

`answer(text, return_table=False)`

- Write the statements, **one blank line**, then the questions, one per line.
- **Two blank lines** start a new, separate problem.
- Use lower case. (The chatbot accepts capitals and punctuation; `answer` is best given plain lower case.)
- A statement it cannot accept is reported as `rejected: ... (reason)`.
- With `return_table=True` you get `(answers, table)`, or a list of tables if there are several problems.

## Working with a `Table`

A `Table` is the memory. `code` turns a sentence into a tree.

```python
from englishai import Table, code

t = Table()
t.context(code("john is my father"))     # True: accepted
t.question(code("is john a boy"))        # True
t.ask(code("who is john"))               # ['john', 'your father']
t.context(code("john is a girl"))        # None: rejected
t.last_error                             # 'contradicts what I already know'
```

`question` returns `True`, `False` or `None`. **`None` means unknown**, not false.

## What you can say

| Kind | Examples |
|---|---|
| Family | `mary is my mother`, `john is bob's father`, `lucy is my sister` |
| Identity and gender | `i am john`, `i am a boy` |
| Events and states | `john kills mary`, `john dies`, `john is alive` |
| Other verbs | `john loves mary`, `john sees mary`, `i want to die` |
| Negation | `mary is not dead`, `lucy is not my sister`, `john does not kill mary` |
| Knowledge and belief | `i know that mary is dead`, `john thinks that mary is alive` |
| Speech | `john says that mary is alive` |

Questions:

- Yes or no: `is mary dead`, `am i your brother`, `does john know that mary is dead`
- Who: `who is mary`, `who am i`, `who killed mary`
- What: `what does john know`, `what does john think`, `what does john say`, `what do i want`
- Mistakes and lies: `is john lying`, `who is mistaken`, `what is john wrong about`

## Truth, belief and lies

| You say | englishai treats it as |
|---|---|
| `mary is dead` | A fact |
| `john knows that ...` | A fact that John also knows |
| `john thinks that ...` | John's belief, which may be wrong |
| `john says that ...` | A claim, neither true nor necessarily believed |

- **Mistaken** (also "wrong" or "deluded"): he thinks something that is false.
- **Lying:** he says something that he himself thinks is false.

```
john thinks that mary is dead
john says that mary is alive

is john lying              ->  True
what is john lying about   ->  mary is alive
is mary alive              ->  None
```

## Tests

```python
englishai.test()     # returns True if everything passes
```

This runs the unit tests in `test_englishai.py` and the question list in `big_tests.py`.

## Files

| File | Purpose |
|---|---|
| `code.py` | English to tree |
| `decode.py` | Tree to English phrases |
| `base.py` | `TreeNode` and tree helpers |
| `infer.py` | Memory and reasoning |
| `rules.txt` | Family, gender, life and death rules |
| `ai.py` | `answer` and "who" sentences |
| `chat.py` | Chatbot |
| `testing.py` | `test()` |

## Extending it

Many rules can be added in `rules.txt` without changing Python. For example:

```
IF x kills y
 TRUE
  ASSERT y is dead
```

New **words** usually need to be added in `code.py`, and names and relations also in `decode.py`. Names listed after `DISTINCT` in `rules.txt` are assumed to be different people.

Run `englishai.test()` after any change.

## Limitations

- The vocabulary is small. Known names are alice, bob, david, emma, james, john, lucy, mary, michael and sarah.
- `john is my friend` is not supported yet.
- There is no sense of time, so a belief cannot change later.
- A "delusion" is treated as any false belief.
- Nothing is saved when the program closes.
- It cannot yet explain why it gave an answer.
- It slows down as the number of people grows, because rules are tried on every combination.
