"""Bigger test list.  Runs as part of englishai.test().
Each case is statements, a blank line, then "question => correct answer".
"has: a, b" means the answer must contain those pieces, in any order.
"""
from .ai import answer

CASES = """
john is my father
i want to kill john
mary killed john

what do i want => has: you want to kill john
who killed john => mary
is john dead => True
is john alive => False
is mary a girl => True


i killed my mother
alice is my sister
alice's mother is mary

is mary alive => False
is mary my mother => True
who killed mary => you


mary is my mother
alice is my sister
i killed alice's mother
bob knows that john knows that my mother is dead
bob thinks that i am a girl

does bob know that mary is dead => True
does bob know that john knows that mary is dead => True
does john know that mary is dead => True
is mary alive => False
do i know that mary is dead => True
does bob think that i am a boy => False
does bob think that i am a girl => True


john is your father
mary is your mother
john is my father
mary is my mother
you are a girl
bob is your brother

who is my sister => has: i am, your sister
who is my brother => has: your brother is, bob
is bob my brother => True
am i your sister => None


john is your father
mary is your mother
you are my sister
you are alice
i am a boy
you want to kill me

who am i => has: you are, john's son, alice's brother
who are you => has: i am alice
who is john => has: my father, your father
do you want to kill alice's brother => True
is john a boy => True
is mary a girl => True
are you john's son => False
is mary your mother => True
am i your brother => True


i am john
i am your father

who am i => has: you are, john, my father
is john your father => True
are you a boy => None
am i a boy => True


mary is john's mother
bob is john's father

is john mary's son => True
is john bob's son => True
is mary bob's sister => None
is john a girl => False


john is bob's father
bob is alice's father

is john alice's father => False
is bob a boy => True
is alice a girl => True
who is john => has: john, bob's father


lucy is my sister
emma is my sister

who is my sister => has: your sisters are, lucy, emma
is lucy emma => None
is lucy my brother => False


lucy is not my sister
john does not kill mary

is lucy my sister => False
does john kill mary => False
is mary dead => None


mary is dead
john thinks that mary is alive

is mary alive => False
is john mistaken => True
what is john wrong about => mary is alive
is john lying => None


john kills mary
john says that mary is alive

did john lie => True
who is lying => john
is john mistaken => False


john thinks that mary is dead
john says that mary is dead

is john lying => False
is john mistaken => None
is mary dead => None


mary is dead
john thinks that mary is alive
john says that mary is alive

is john lying => False
is john deluded => True


john thinks that bob is alive
mary thinks that bob is dead
bob is dead

who is mistaken => john
is mary mistaken => False


john knows that mary thinks that bob is dead

is bob dead => None
does john know that mary thinks that bob is dead => True


i think that lucy is alive
lucy is dead

am i mistaken => True
what do i think => has: you think that lucy is alive


john is alive
john is dead

is john alive => True


bob is a boy
bob is a girl

is bob a boy => True
is bob a girl => False


john is my brother
i am a boy

am i john's brother => True
is john a boy => True


i want to die

what do i want => you want to be dead
am i dead => None


alice is my mother
alice's mother is mary

is mary alice's mother => True
is mary a girl => True
is alice my father => False


john is not a boy

is john a girl => False
is john a boy => True


mary was killed by john

did john kill mary => True
was mary killed by john => True
who was mary killed by => john
by whom was mary killed => john
who was killed by john => mary
who is mary's killer => john
is mary dead => True


bob got murdered by me
mary was not killed by john
lucy is loved by alice
emma's murdered by bob

who killed bob => you
did john kill mary => False
was mary killed by john => False
does alice love lucy => True
is lucy loved by alice => True
did bob kill emma => True


bob is thought by john to be dead
mary is believed to be alive by bob

does john think that bob is dead => True
does bob think that mary is alive => True
is bob dead => None


john believes mary to be dead
in bob's opinion mary is alive

does john think that mary is dead => True
does bob think mary is alive => True


the father of alice is john
mary is the mother of alice

is john alice's father => True
who is the father of alice => has: john
who is the mother of alice => has: mary
what is the name of alice's father => has: john


alice has a sister named lucy
lucy is one of my sisters
my name is john
my dad's name is bob

is lucy alice's sister => True
does alice have a sister named lucy => True
is lucy my sister => True
am i john => True
is bob my father => True


john and alice are siblings

is john alice's brother => True
is alice john's sister => True
are john and alice siblings => True
is alice a sibling of john => True


john is alice's parent
bob is a child of mary
lucy and john are siblings

is john alice's father => True
is bob mary's son => True
is john lucy's brother => True


emma is a girl
emma is lucy's parent

is emma lucy's mother => True


john's mom is mary
bob's daddy is john
alice is a lady
bob is a guy

is mary john's mother => True
is john bob's father => True
is alice a girl => True
is bob a boy => True
is bob male => True


john murdered mary
bob passed away

who slew mary => john
did john murder mary => True
is mary deceased => True
did bob die => True
is bob still living => False


john doesn't kill mary
bob never killed alice
lucy isn't dead at all
emma is no longer alive
john is no girl

did john kill mary => False
did bob kill alice => False
is lucy dead => False
is emma dead => True
isn't emma alive => True
is john a girl => False


i wanna die
john would like to kill bob

what do i want => you want to be dead
what does john want => has: john wants bob to be dead


john believes mary is dead
bob reckons that john is alive
alice is sure that lucy is alive

does john think mary is dead => True
does john believe that mary is dead => True
does bob suppose john is alive => True
is alice convinced that lucy is alive => True
what is alice's opinion on lucy => alice thinks that lucy is alive


john thinks that mary is dead
john thinks that bob is alive

what does john believe about mary => john thinks that mary is dead
what is john's opinion of bob => john thinks that bob is alive
tell me what john thinks about mary => john thinks that mary is dead


john realizes mary is dead

is mary dead => True
is john aware that mary is dead => True


mary is alive

is it true that mary is alive => True
is it false that mary is alive => False
is it not true that mary is alive => False
tell me if mary is alive => True
do you know whether mary is alive or not => True
can you tell me is it the case that mary is dead => False


it is not true that john killed mary
it is true that bob is dead

did john kill mary => False
is bob dead => True


john killed mary

tell me who killed mary => john
could you tell me who killed mary please => john
do you know who mary's killer is => john
tell me who mary's killer is => john
i want to know who is dead => mary


alice is my sister

tell me who alice is => has: your sister
tell me about alice => has: your sister


john thinks that mary is dead
john claims mary is alive

is john telling the truth => False
is john being honest => False
is john fibbing => True
did john tell a lie => True
did john tell the truth => False
tell me if john is lying => True
is it true that john is telling the truth => False
who is not telling the truth => john
what did john claim => john says that mary is alive
what did john lie about => mary is alive
what did john say about mary => john says that mary is alive
has john claimed that mary is alive => True


mary is dead
john insists that mary is alive

did john claim that mary is alive => True
is john telling the truth => None


mary is dead
john thinks that mary is alive

is john right => False
is john not telling the truth => None
is john incorrect => True
did john make a mistake => True
what did john get wrong => mary is alive


mary is dead but john thinks she is alive

is mary alive => False
is john mistaken => True
does john think that mary is alive => True


lucy and emma are my sisters

who are my sisters => your sisters are lucy and emma
how many sisters do i have => i know of 2: lucy and emma
do i have a sister => yes: lucy and emma
are lucy and emma my sisters => True
do i have a brother => not that i know of


alice's parents are john and mary

is john alice's father => True
is mary alice's mother => True
who are alice's parents => alice's parents are john and mary
does alice have a father => yes: john


john and bob are boys, and mary and alice are girls

is john a boy => True
is bob a boy => True
is alice a girl => True
are mary and alice girls => True


neither john nor bob is dead

is john dead => False
is bob alive => True
are john and bob alive => True


john killed mary and bob

did john kill mary => True
did john kill bob => True
are mary and bob dead => True
did john kill mary and bob => True
why is mary dead => john killed mary
why did bob die => john killed bob


john and bob think that mary is dead

does john think that mary is dead => True
does bob think that mary is dead => True


john thinks that mary is dead and that bob is alive

does john think that mary is dead => True
does john think that bob is alive => True
is mary dead => None


john is a boy, mary is a girl and bob thinks that mary is alive

is john a boy => True
is mary a girl => True
does bob think that mary is alive => True


remember that mary is dead
did you know that bob is alive?

mary is dead, right? => True
bob is dead, isn't he? => False
is mary dead or alive => mary is dead
is bob dead or alive => bob is alive
is mary dead and is bob alive => True
is john dead or alive => i do not know which
why is john dead => i do not know why
tell me everything about mary => mary is dead


mary and lucy are sisters
alice and bob are my parents

is mary lucy's sister => True
is lucy mary's sister => True
are mary and lucy sisters => True
is it true that alice is my mother and bob is my father => True
who are my parents => your parents are bob and alice
is it true that mary and lucy are alive => None


tom is my friend
john is mary's husband
anna is bob's wife

am i tom's friend => True
who is my friend => has: tom
is mary john's wife => True
is john a boy => True
is anna a girl => True
is bob anna's husband => True
is peter married to mary => None


john is bob's father
mary is john's mother
peter is john's father

is peter bob's grandfather => True
is mary bob's grandmother => True
is bob peter's grandson => True


john is bob's father
tom is john's brother
lisa is john's sister
sam is tom's son

is tom bob's uncle => True
is lisa bob's aunt => True
is bob tom's nephew => True
is sam bob's cousin => True
is bob sam's cousin => True


ravi is a boy
meera is ravi's grandchild
anu marries arjun

is meera ravi's granddaughter => None
is arjun anu's spouse => True
is anu arjun's spouse => True


john is tall
mary is happy
bob is dead
priya is asleep

is john short => False
is mary sad => False
is bob awake => False
is priya awake => False
is john happy => None


john hopes that mary is alive
bob fears that john is dead

does john hope that mary is alive => True
is mary alive => None
does bob fear that john is dead => True
what does john hope => john hopes that mary is alive


john is my grandpa
mary is my auntie
tom is my bestie

is john my grandfather => True
is mary my aunt => True
is tom my friend => True
is john a boy => True


sam and lisa are friends
john, tom and bob are tall

are sam and lisa friends => True
is sam lisa's friend => True
are john and tom tall => True
is bob short => False


john teaches mary
john teaches bob

is john mary's teacher => True
is mary john's student => True
are mary and bob classmates => True
who is my teacher => i do not know who your teacher is
is mary bob's teacher => None


tom employs mary
bob is tom's employee

is tom mary's boss => True
is mary bob's colleague => True
are mary and bob colleagues => True
is bob tom's employee => True


anna is john's doctor
bob is john's enemy

is john anna's patient => True
is john bob's enemy => True
is bob john's friend => False
does bob trust john => False


sam is my friend
peter is lisa's neighbour

does sam trust me => True
is lisa peter's neighbor => True


john is taller than bob
bob is taller than tom

is john taller than tom => True
is tom shorter than john => True
is tom taller than john => False
who is taller than tom => has: john, bob
is john older than tom => None


mary is older than alice
alice is not richer than mary

is alice younger than mary => True
is alice older than mary => False
is alice richer than mary => False


john thinks that bob is stronger than tom

does john think that bob is stronger than tom => True
is bob stronger than tom => None


mary is starving
john is asleep

is mary full => False
is john busy => False
is mary tired => None
"""


def run():
    passed, failures, total = 0, [], 0
    for number, block in enumerate(CASES.strip().split("\n\n\n"), 1):
        context, questions = block.split("\n\n")
        pairs = [q.split(" => ") for q in questions.splitlines()]
        total += len(pairs)
        try:
            got = answer(context + "\n\n" + "\n".join(q for q, _ in pairs)).split("\n")
        except Exception as e:
            failures.append(f"case {number}: CRASH {type(e).__name__}: {e}")
            continue
        notes = [x for x in got if x.startswith("rejected:")]
        got = got[len(notes):]
        for (q, want), have in zip(pairs, got):
            if want.startswith("has: "):
                ok = all(piece in have for piece in want[5:].split(", "))
            else:
                ok = have == want
            if ok:
                passed += 1
            else:
                failures.append(f"case {number}: {q}\n      expected: {want}\n      got:      {have}")
                failures.extend("      " + n for n in notes)
    print(f"{passed} of {total} passed")
    if failures:
        print("\n".join(failures))
    return not failures

