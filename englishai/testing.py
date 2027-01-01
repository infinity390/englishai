"""englishai.test() runs every test."""

def test():
    """Run the rule checks and the big question list.  True if all pass."""
    from . import big_tests, bug_tests, reasoning_tests, rule_tests

    print("\nbig question list:")
    big = big_tests.run()
    fixed = bug_tests.run()
    new = reasoning_tests.run()
    return rule_tests.run() and new and fixed and big
