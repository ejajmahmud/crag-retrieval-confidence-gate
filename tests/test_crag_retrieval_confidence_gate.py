import unittest
from crag_retrieval_confidence_gate import CragAction, CragConfidenceGate


class TestCragRetrievalConfidenceGate(unittest.TestCase):
    def test_routes_correct_ambiguous_and_incorrect(self):
        gate = CragConfidenceGate(correct_threshold=0.65, incorrect_threshold=0.25)
        c1 = gate.evaluate("RFC 8707 OAuth PKCE", ["RFC 8707 OAuth PKCE specification", "Pasta recipe"])
        self.assertEqual(c1.action, CragAction.CORRECT)
        self.assertEqual(len(c1.kept_chunks), 1)
        self.assertEqual(len(c1.dropped_chunks), 1)

        c2 = gate.evaluate("RFC 8707 OAuth PKCE", ["Generic OAuth guide without specifics"])
        self.assertEqual(c2.action, CragAction.AMBIGUOUS)

        c3 = gate.evaluate("RFC 8707 OAuth PKCE", ["Gardening tips for tomatoes"])
        self.assertEqual(c3.action, CragAction.INCORRECT)
        self.assertEqual(c3.kept_chunks, [])
        self.assertIn("8707", c3.rewritten_query)


if __name__ == "__main__":
    unittest.main()
