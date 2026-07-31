"""
Back-reference explanation resolution (Failure Mode F8).

Some questions carry a short back-reference sentence in place of a real
explanation, e.g. "See the explanation of the above question." This module
resolves those in place, walking backward to the nearest previous question
in the same heading block (matching subject/chapter/topic) that has a real
explanation, transitively (Q10 -> Q9 -> Q8 resolves to Q8's explanation).

This operates over the already-parsed, ordered list of `Question` objects
produced by `QuestionParser` (document order == physical reading order),
not over a single `QuestionBlock` — resolving a back-reference inherently
requires looking at *other* questions, which a single-block parse cannot
see.
"""

from __future__ import annotations

from core.rules import (
    BACK_REFERENCE_EXPLANATION_WORD_PATTERN,
    BACK_REFERENCE_POINTER_WORD_PATTERN,
    BACK_REFERENCE_START_PATTERN,
)
from models.question import Question


def is_back_reference(explanation: str) -> bool:
    """
    True if `explanation` is a back-reference placeholder (Failure Mode F8)
    rather than real explanation prose.

    Detected by shape (starts with "See", mentions "explanation", mentions
    "above"/"previous") rather than one fixed string, since the real source
    PDF contains many distinct wordings of this same idea.
    """
    text = explanation.strip()

    if not text:
        return False

    if not BACK_REFERENCE_START_PATTERN.match(text):
        return False

    if not BACK_REFERENCE_EXPLANATION_WORD_PATTERN.search(text):
        return False

    if not BACK_REFERENCE_POINTER_WORD_PATTERN.search(text):
        return False

    return True


def _nearest_previous_index(questions: list[Question], index: int) -> int | None:
    """
    Return the index of the question immediately preceding `index` within
    the same heading block (matching subject, chapter, and topic), or None
    if `index` is the first question in the list or the first question in
    its heading block.

    This is the real resolution strategy used in production. It only ever
    moves to a strictly smaller index, so it cannot itself produce a cycle;
    `_resolve` still guards against one defensively (see its docstring).
    """
    if index <= 0:
        return None

    current = questions[index]
    previous_index = index - 1
    previous = questions[previous_index]

    same_heading = (
        previous.subject == current.subject
        and previous.chapter == current.chapter
        and previous.topic == current.topic
    )

    if not same_heading:
        return None

    return previous_index


def _resolve(
    questions: list[Question],
    index: int,
    in_progress: set[int],
) -> str | None:
    """
    Return the resolved explanation text for `questions[index]`, or None if
    it cannot be resolved.

    Returns None (unresolved) rather than guessing when:
    - the chain runs off the start of the heading block without ever
      finding a real explanation ("broken chain"), or
    - the chain loops back on an index already being resolved further up
      the current call stack ("cyclic chain") — `in_progress` is the guard
      that catches this and prevents infinite recursion. The real
      `_nearest_previous_index` strategy above cannot produce this case (it
      only ever steps to a strictly smaller index), so this guard is
      defensive: it keeps the resolver safe even if the target-lookup
      strategy is ever changed later. It is exercised directly in tests
      against a deliberately corrupted reference graph.
    """
    if index in in_progress:
        return None

    text = questions[index].explanation

    if not is_back_reference(text):
        return text

    in_progress.add(index)
    try:
        target = _nearest_previous_index(questions, index)

        if target is None:
            return None

        return _resolve(questions, target, in_progress)
    finally:
        in_progress.discard(index)


def resolve_back_references(questions: list[Question]) -> None:
    """
    Resolve every back-reference explanation (Failure Mode F8) in
    `questions`, in place.

    Questions are processed in document order, so by the time a later
    question looks backward at an earlier one, that earlier question's own
    explanation has already been fully resolved (or already left as
    unresolved) — this is what makes a single backward step per question
    equivalent to a full transitive walk, without needing to re-walk the
    whole chain from scratch each time.

    Unresolved chains (broken or, defensively, cyclic) are left as an empty
    string — the same "MISSING" convention already used for `answer` /
    `answer_status` — rather than guessed. Questions whose explanation is
    not a back-reference are left completely untouched.
    """
    for index, question in enumerate(questions):
        if not is_back_reference(question.explanation):
            continue

        resolved = _resolve(questions, index, in_progress=set())
        question.explanation = resolved if resolved else ""
