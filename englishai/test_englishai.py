"""Unit tests.  Run them with:  englishai.test()"""
import importlib
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
ai = importlib.import_module(__package__ or HERE.name)


class EnglishAITest(unittest.TestCase):
    def check(self, statements, questions):
        text = "\n".join(statements) + "\n\n" + "\n".join(q for q, _ in questions)
        got = ai.answer(text).split("\n")
        self.assertEqual(got, [a for _, a in questions])

    def rejected(self, before, statement):
        table = ai.Table()
        for s in before:
            self.assertTrue(table.context(ai.code(s)), s)
        self.assertIsNone(table.context(ai.code(statement)), statement)

    def test_family(self):
        self.check(["mary is john's mother"], [
            ("is john mary's son", "True"),
            ("who is mary", "mary is john's mother"),
            ("is mary a boy", "False"),
        ])

    def test_kill(self):
        self.check(["john kills mary"], [
            ("is mary dead", "True"),
            ("does john know that mary is dead", "True"),
            ("who kills mary", "john"),
        ])

    def test_think_is_not_fact(self):
        self.check(["i think that lucy is alive"], [
            ("is lucy alive", "None"),
            ("what do i think", "you think that lucy is alive"),
        ])

    def test_knows_only_what_was_told(self):
        self.check(["bob is dead", "john knows that mary is alive"], [
            ("is mary alive", "True"),
            ("does john know that bob is dead", "None"),
        ])

    def test_nested_knowledge_survives(self):
        self.check(["john knows that mary thinks that bob is dead",
                    "john knows that alice is alive"], [
            ("does john know that mary thinks that bob is dead", "True"),
            ("does john know that alice is alive", "True"),
            ("does john think that alice is alive", "True"),
        ])

    def test_delusion(self):
        self.check(["mary is dead", "john thinks that mary is alive"], [
            ("is john deluded", "True"),
            ("what is john wrong about", "mary is alive"),
            ("who is mistaken", "john"),
            ("is mary alive", "False"),
        ])

    def test_true_belief(self):
        self.check(["mary is dead", "john thinks that mary is dead"], [
            ("is john mistaken", "False"),
        ])

    def test_unverified_belief(self):
        self.check(["john thinks that mary is alive"], [("is john mistaken", "None")])

    def test_lie(self):
        self.check(["john thinks that mary is dead", "john says that mary is alive"], [
            ("is john lying", "True"),
            ("what is john lying about", "mary is alive"),
            ("what does john say", "john says that mary is alive"),
            ("is mary alive", "None"),
        ])

    def test_honest_mistake(self):
        self.check(["mary is dead", "john thinks that mary is alive",
                    "john says that mary is alive"], [
            ("is john lying", "False"),
            ("is john mistaken", "True"),
        ])

    def test_killer_lies(self):
        self.check(["john kills mary", "john says that mary is alive"], [
            ("did john lie", "True"),
            ("who is lying", "john"),
        ])

    def test_lie_needs_known_belief(self):
        self.check(["mary is dead", "john says that mary is alive"], [
            ("is john lying", "None"),
        ])

    def test_belief_about_family(self):
        self.check(["lucy is not my sister", "bob thinks that lucy is my sister"], [
            ("is bob deluded", "True"),
            ("what is bob wrong about", "lucy is your sister"),
        ])

    def test_own_mistake(self):
        self.check(["bob is dead", "i think that bob is alive"], [
            ("am i mistaken", "True"),
        ])

    def test_contradictory_claims(self):
        self.check(["john thinks that mary is dead", "john says that mary is dead",
                    "john says that mary is alive"], [
            ("is john lying", "True"),
            ("does john say that mary is dead", "True"),
        ])

    def test_who_am_i(self):
        self.check(["i am john", "i am your father"], [
            ("who am i", "you are john and my father"),
            ("who is your father", "you are john and my father"),
        ])

    def test_who_with_nothing_known(self):
        self.check(["i am john"], [
            ("who is lucy", "i know nothing more about lucy"),
            ("who is my sister", "i do not know who your sister is"),
        ])

    def test_who_with_two_sisters(self):
        self.check(["lucy is my sister", "emma is my sister"], [
            ("who is my sister", "your sisters are lucy and emma"),
        ])

    def test_negated_relation(self):
        self.check(["lucy is not my sister"], [("is lucy my sister", "False")])
        self.rejected(["lucy is not my sister"], "lucy is my sister")
        self.rejected(["lucy is my sister"], "lucy is not my sister")

    def test_negated_verb(self):
        self.check(["john does not kill mary"], [("does john kill mary", "False")])
        self.rejected(["john does not kill mary"], "john kills mary")
        self.rejected(["john kills mary"], "john does not kill mary")

    def test_rejections_are_reported(self):
        out = ai.answer("john is alive\njohn is dead\n\nis john alive")
        self.assertEqual(out.split("\n"), [
            "rejected: john is dead (contradicts what I already know)", "True"])

    def test_unknown_word_does_not_crash(self):
        out = ai.answer("john zorbs mary\njohn is a boy\n\nis john a boy")
        self.assertTrue(out.startswith("rejected: john zorbs mary"))
        self.assertTrue(out.endswith("True"))

    def test_return_table(self):
        out, table = ai.answer("john is a boy\n\nis john a boy", return_table=True)
        self.assertEqual(out, "True")
        self.assertIsInstance(table, ai.Table)

    def test_compound_is_all_or_nothing(self):
        bot = ai.chat.ChatBot()
        bot.reply("john is dead")
        self.assertTrue(bot.reply("mary is dead and john is alive").startswith("i cannot accept"))
        self.assertEqual(bot.reply("is mary dead"), "i do not know.")

    def test_unclear_scope_is_refused(self):
        bot = ai.chat.ChatBot()
        self.assertIn("cannot tell whether", bot.reply("john thinks that mary is dead and bob is alive"))
        self.assertIn("who \"he\" is", bot.reply("john is a boy and bob thinks he is dead"))
        self.assertEqual(bot.told, [])

    def test_several_sentences_in_one_message(self):
        bot = ai.chat.ChatBot()
        self.assertEqual(bot.reply("Mary is dead. Is she alive? Is mary alive?").split("\n")[-1], "no.")

    def test_fragment_is_not_a_fact(self):
        bot = ai.chat.ChatBot()
        self.assertIn("do not understand", bot.reply("john, mary"))
        self.assertEqual(bot.told, [])

    def test_new_names(self):
        bot = ai.chat.ChatBot()
        self.assertEqual(bot.reply("add name zara"), "okay, zara is a name.")
        self.assertEqual(bot.reply("zara is my friend"), "okay.")
        self.assertEqual(bot.reply("who is my friend"), "your friend is zara")
        self.assertTrue(bot.reply("add name dead").startswith("i cannot use"))

    def test_parents_cannot_be_circular(self):
        self.rejected(["john is bob's father"], "bob is john's father")

    def test_forget(self):
        bot = ai.chat.ChatBot()
        bot.reply("mary is dead")
        bot.reply("bob is alive")
        self.assertEqual(bot.reply("forget that mary is dead"), "forgotten: mary is dead")
        self.assertEqual(bot.reply("is mary dead"), "i do not know.")
        self.assertEqual(bot.reply("is bob alive"), "yes.")
        bot.reply("undo")
        self.assertEqual(bot.reply("is bob alive"), "i do not know.")


if __name__ == "__main__":
    unittest.main()
