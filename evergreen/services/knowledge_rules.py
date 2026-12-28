"""Match a question to a stored answer. Pure logic, no guessing."""
import re

# Questions with these words are about the alliance's own rules
ALLIANCE_WORDS = {"our", "we", "evergreen", "alliance", "require", "required", "requirement"}
# Part of a game term, so not a sign of an alliance question
GAME_PHRASES = ("minimum military requirement",)


def words(text: str) -> set[str]:
    found = re.findall(r"[a-z0-9]+", text.lower())
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in found}


def about_alliance(question: str) -> bool:
    text = question.lower()
    for phrase in GAME_PHRASES:
        text = text.replace(phrase, "")
    return bool(set(re.findall(r"[a-z]+", text)) & ALLIANCE_WORDS)


def _score(keywords: str, asked: set[str]) -> int:
    """Words in the longest phrase that appears whole in the question."""
    phrases = [words(p) for p in keywords.split(",")]
    return max((len(p) for p in phrases if p and p <= asked), default=0)


def best_answer(question: str, server: list[dict], game: list[dict]) -> dict | None:
    """The server's own entries win. Game facts never answer alliance questions."""
    asked = words(question)
    pools = [server] if about_alliance(question) else [server, game]
    for pool in pools:
        ranked = [(_score(e["keywords"], asked), e) for e in pool]
        score, entry = max(ranked, key=lambda r: r[0], default=(0, None))
        if score:
            return entry
    return None


def parse_lines(text: str) -> tuple[list[tuple[str, str]], int]:
    """'keywords | answer' per line. Returns (entries, number of unusable lines)."""
    entries, bad = [], 0
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        keywords, _, answer = line.partition("|")
        if words(keywords) and answer.strip():
            entries.append((keywords.strip().lower(), answer.strip()[:1500]))
        else:
            bad += 1
    return entries, bad
