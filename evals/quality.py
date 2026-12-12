"""Run fixed offline probes. Only synthetic case IDs and decisions are emitted."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/interview-recording-review/scripts"))
import recording

CASES = [
    ("normal", True, 0.25, 1.5, "  回答  ", {}, []),
    ("clamp-left", True, -1, 1, "追问", {}, ["timestamp_clamped"]),
    ("clamp-right", True, 1, 3, "答复", {}, ["timestamp_clamped"]),
    ("low-confidence", True, 0, 2, "核对", {"avg_logprob": -2}, ["low_model_confidence"]),
    ("potential-silence", True, 1, 2, "待听", {"no_speech_prob": .99}, ["possible_non_speech"]),
    ("null-text", False, 0, 1, None, {}, []),
    ("numeric-text", False, 0, 1, 42, {}, []),
    ("blank", False, 0, 1, "  ", {}, []),
    ("backwards", False, 1, 0, "倒序", {}, []),
    ("outside", False, 2, 3, "范围外", {}, []),
]


def probe(start, end, text, extra, flags):
    row = recording.normalize_segment(dict(start=start, end=end, text=text, **extra), 90, 2)
    if row is None:
        return False
    if isinstance(text, str) and text.strip() and 0 <= start < end <= 2:
        if row["text"] != text.strip():
            raise AssertionError("Text changed")
    if (row["start"], row["end"], row["quality_flags"]) != (90 + max(start, 0), 90 + min(end, 2), flags):
        raise AssertionError("Wrong time or flags")
    return True


def main():
    rows = []
    for name, expected, *args in CASES:
        row = dict(id=name, expected=expected)
        try:
            observed = probe(*args)
            if type(observed) is not bool:
                raise TypeError("Expected a binary decision")
            row["actual"] = observed
        except Exception as error:
            row.update(actual=None, error=type(error).__name__)
        rows.append(row)
    failures = [row["id"] for row in rows if row["actual"] != row["expected"]]
    print(json.dumps(dict(suite="interview-recording-review", version=1, cases=rows, failures=failures), indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
