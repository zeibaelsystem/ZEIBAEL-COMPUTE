import unittest
from pathlib import Path
from scripts import stage3_compute, recovery_compute
from scripts.fixture_numeric import check, close

class ScientificFixtureChecks(unittest.TestCase):
    def test_common_checks_keep_finite_tolerance_and_failure_contract(self):
        for module in (stage3_compute, recovery_compute):
            self.assertIs(module.check, check)
            self.assertIs(module.close, close)
            module.check(True, "unused")
            module.close(1.0000001, target=1)
            module.close(2.01, 2, tol=.02)
            for value in (float("nan"), float("inf"), 2):
                with self.subTest(module=module.__name__, value=value):
                    with self.assertRaisesRegex(RuntimeError, "Expected 1"):
                        module.close(value, 1)
            with self.assertRaisesRegex(RuntimeError, "^failure$"):
                module.check(False, "failure")

    def test_both_entrypoints_reject_unapproved_engines(self):
        for module in (stage3_compute, recovery_compute):
            with self.assertRaisesRegex(ValueError, "Unapproved engine"):
                module.run("not_an_approved_engine", Path("."))

if __name__ == "__main__":
    unittest.main()
