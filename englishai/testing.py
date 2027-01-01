"""englishai.test() runs every test."""
import sys
import unittest


def test():
    """Run the unit tests and the big question list.  True if all pass."""
    from . import big_tests, test_englishai

    suite = unittest.defaultTestLoader.loadTestsFromModule(test_englishai)
    units = unittest.TextTestRunner(stream=sys.stdout).run(suite)
    print("\nbig question list:")
    big = big_tests.run()
    return units.wasSuccessful() and big
