"""CLI for CRAG Retrieval Confidence Gate."""
import argparse
import json
from .core import CragConfidenceGate


def main():
    parser = argparse.ArgumentParser(description="Grade RAG evidence chunks using CRAG gate")
    parser.add_argument("--query", default="RFC 8707 resource indicator")
    args = parser.parse_args()

    res = CragConfidenceGate().evaluate(args.query, ["RFC 8707 binds OAuth tokens to a resource indicator URI.", "Unrelated weather note."])
    print(json.dumps({"action": res.action.value, "top_score": res.top_score, "kept": len(res.kept_chunks)}, indent=2))


if __name__ == "__main__":
    main()
