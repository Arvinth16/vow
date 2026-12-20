import unittest

from solution import process_ledger


class TestProcessLedger(unittest.TestCase):
    def test_spec_example(self):
        self.assertEqual(
            process_ledger(["open alice 100", "withdraw alice 30", "transfer alice bob 5",
                            "open bob 1", "transfer alice bob 20", "close bob"]),
            ["ok", "ok", "error: unknown", "ok", "ok", "error: nonzero", "alice=50", "bob=21"])

    def test_empty(self):
        self.assertEqual(process_ledger([]), [])

    def test_malformed(self):
        self.assertEqual(process_ledger([""]), ["error: malformed"])
        self.assertEqual(process_ledger(["open a"]), ["error: malformed"])
        self.assertEqual(process_ledger(["open a 0"]), ["error: malformed"])
        self.assertEqual(process_ledger(["open a 000"]), ["error: malformed"])
        self.assertEqual(process_ledger(["open a -1"]), ["error: malformed"])
        self.assertEqual(process_ledger(["open a 1.5"]), ["error: malformed"])
        self.assertEqual(process_ledger(["open a \u0661"]), ["error: malformed"])
        self.assertEqual(process_ledger(["OPEN a 1"]), ["error: malformed"])
        self.assertEqual(process_ledger(["open  1"]), ["ok", "=1"])
        self.assertEqual(process_ledger(["close"]), ["error: malformed"])
        self.assertEqual(process_ledger(["transfer a b"]), ["error: malformed"])

    def test_malformed_changes_nothing(self):
        self.assertEqual(process_ledger(["open a 5", "deposit a 0", "close a"]),
                         ["ok", "error: malformed", "error: nonzero", "a=5"])

    def test_leading_zeros(self):
        self.assertEqual(process_ledger(["open a 007", "withdraw a 0007", "close a"]),
                         ["ok", "ok", "ok"])
        self.assertEqual(process_ledger(["open a 007", "withdraw a 0008"]),
                         ["ok", "error: insufficient", "a=7"])

    def test_exists_and_reuse(self):
        self.assertEqual(process_ledger(["open a 1", "open a 2"]), ["ok", "error: exists", "a=1"])
        self.assertEqual(process_ledger(["open a 1", "withdraw a 1", "close a", "open a 2"]),
                         ["ok", "ok", "ok", "error: exists"])

    def test_deposit_withdraw(self):
        self.assertEqual(process_ledger(["deposit x 1"]), ["error: unknown"])
        self.assertEqual(process_ledger(["withdraw x 1"]), ["error: unknown"])
        self.assertEqual(process_ledger(["open a 5", "withdraw a 6", "withdraw a 5"]),
                         ["ok", "error: insufficient", "ok", "a=0"])
        self.assertEqual(
            process_ledger(["open a 5", "withdraw a 5", "close a", "deposit a 1", "withdraw a 1"]),
            ["ok", "ok", "ok", "error: closed", "error: closed"])

    def test_transfer_order(self):
        # unknown is checked before closed, closed before self, self before insufficient
        self.assertEqual(process_ledger(["transfer a a 1"]), ["error: unknown"])
        self.assertEqual(
            process_ledger(["open a 1", "open b 1", "withdraw b 1", "close b", "transfer a b 1"]),
            ["ok", "ok", "ok", "ok", "error: closed", "a=1"])
        self.assertEqual(process_ledger(["open a 5", "transfer a a 9"]),
                         ["ok", "error: self", "a=5"])
        self.assertEqual(process_ledger(["open a 5", "open b 1", "transfer a b 9"]),
                         ["ok", "ok", "error: insufficient", "a=5", "b=1"])
        self.assertEqual(process_ledger(["open a 5", "open b 1", "transfer a x 1"]),
                         ["ok", "ok", "error: unknown", "a=5", "b=1"])
        self.assertEqual(process_ledger(["open a 5", "open b 1", "transfer a b 5"]),
                         ["ok", "ok", "ok", "a=0", "b=6"])

    def test_close(self):
        self.assertEqual(process_ledger(["close q"]), ["error: unknown"])
        self.assertEqual(process_ledger(["open a 1", "withdraw a 1", "close a", "close a"]),
                         ["ok", "ok", "ok", "error: closed"])
        self.assertEqual(process_ledger(["open a 1", "withdraw a 1", "close a", "transfer a a 1"]),
                         ["ok", "ok", "ok", "error: closed"])

    def test_output_sorted_and_only_open(self):
        out = process_ledger(["open b 2", "open B 3", "open a 1", "open _ 4",
                              "withdraw a 1", "close a"])
        self.assertEqual(out, ["ok", "ok", "ok", "ok", "ok", "ok", "B=3", "_=4", "b=2"])

    def test_empty_name_token(self):
        # a double space yields an empty token, which is a valid (empty) name
        self.assertEqual(process_ledger(["open  5", "close "]),
                         ["ok", "error: nonzero", "=5"])

    def test_huge_amount(self):
        big = "9" * 5000
        self.assertEqual(process_ledger([f"open a {big}", f"withdraw a {big}", "close a"]),
                         ["ok", "ok", "ok"])
        out = process_ledger([f"open a {big}", "close a"])
        self.assertEqual(out, ["ok", "error: nonzero", f"a={big}"])


if __name__ == "__main__":
    unittest.main()
