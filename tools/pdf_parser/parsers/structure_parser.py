from copy import deepcopy
import re

from core.rules import (
    SUBJECTS,
    QUESTION_PATTERN,
    ANSWER_PATTERN,
    EXAM_PATTERN,
    OPTION_PATTERN,
)

from models.parser_context import ParserContext
from models.question_block import QuestionBlock

from parsers.index_harvester import (
    harvest_index,
    entries_match,
    entries_match_strict,
    normalize_entry_text,
    parse_page_marker,
)


class StructureParser:

    DEBUG = False

    def __init__(self):

        self.context = ParserContext()

        self.question_blocks = []

        self.current_block = None

        # Handles:
        #
        # 37.
        # What is...
        #
        self.pending_question = False
        self.pending_question_number = None

        # Stage-0 INDEX harvesting: ordered (subject, chapter/topic) entries
        # parsed from the document's own front-matter INDEX, used as a
        # best-effort reference to correctly advance subject/chapter/topic
        # in the body even when the real body divider text is corrupted.
        # Populated by `parse()`; empty until then.
        self.index_entries = []
        self.index_pointer = 0

        # Page-range activation: ONLY for zero-children "subject"-kind
        # entries (e.g. "Environment & Ecology 282-291", printed with no
        # "l "/"q " bulleted breakdown at all). These have empty norm/
        # display by construction (see `harvest_index`), so `entries_match`/
        # `entries_match_strict` can never select them via text -- page
        # number is the *only* signal that can ever activate them, so
        # firing immediately when their start_page is reached is always
        # safe (nothing else could ever claim them).
        #
        # Deliberately NOT generalized to chapter/topic entries: traced
        # directly against the real corpus, doing so caused ~1,390 records
        # across every subject to get reclassified a few questions early,
        # because `DocumentBuilder` emits each page's marker before that
        # page's real text, so a chapter/topic page marker always arrives
        # before any of that page's own content -- including tail content
        # that still legitimately belongs to the previous chapter/topic.
        # Chapter/topic divider text that gets missed by ordinary text
        # matching is instead recovered via `pending_heading_candidates`
        # below (see `finish_question()`), which preserves text-based
        # detection's precision instead of substituting page numbers for it.
        # Keyed by start_page -> list of (position_in_index_entries, entry).
        self.page_activation_by_start_page = {}
        self.current_page = None

        # The `kind` ("subject" | "chapter" | "topic") of whichever entry
        # most recently determined context, whether via text match or page
        # activation. Used only to keep a zero-children "subject"-kind
        # entry a true terminal node -- no unmatched heading-shaped line
        # may invent a chapter/topic under it (confirmed real case:
        # "ENVIRONMENT" is genuine heading text right after Environment &
        # Ecology activates, but must not become its topic). Naturally
        # resets to "chapter"/"topic" once real structure resumes, so it
        # never suppresses anything for subjects that do have children.
        self.last_activated_kind = None

        # Indices (into `self.current_block.lines`) of heading-shaped lines
        # appended while a question block was still open -- i.e. lines that
        # `is_heading()` would treat as a real divider if only they'd been
        # seen with the block already closed (the two-line/single-line
        # lookaheads in `process_lines()` didn't catch them either, e.g.
        # because more prose follows before the next real question).
        # Root cause this fixes (confirmed real case: "EConomiC
        # DEvEloPmEnt", the real, if OCR-mangled, "Economic Development"
        # divider): such a line used to be silently absorbed as body noise
        # into whatever question was still open, and `try_advance_index`
        # was never even given a chance to test it. Re-evaluated in
        # `finish_question()`, once the block's full content is known --
        # a confirmed INDEX match there means it genuinely was a heading
        # (pulled back out of the block, used to advance context); no
        # match means it's left exactly where it already was, so nothing
        # changes for the (overwhelmingly common) case of a line that just
        # happens to be heading-shaped prose.
        self.pending_heading_candidates = []

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    def debug(self, *args):

        if self.DEBUG:
            print(*args)

    def is_subject(self, line: str) -> bool:

        return line.upper() in SUBJECTS

    def is_question_start(self, line: str) -> bool:
        return bool(re.match(r"^\d+\.\s*$", line)
        or re.match(r"^\d+\.\s+\S", line)

    )

    def is_question_number_only(self, line: str) -> bool:

        return bool(re.match(r"^\d+\.\s*$", line))

    def is_exam_line(self, line: str) -> bool:

        return bool(EXAM_PATTERN.search(line))

    def is_answer_line(self, line: str) -> bool:

        return bool(ANSWER_PATTERN.match(line))

    def is_option(self, line: str) -> bool:

        return bool(OPTION_PATTERN.match(line))

    def current_block_has_options(self) -> bool:
        """
        Failure Mode F2 guard: True once the block currently being
        accumulated has seen at least one real option line. Used to tell a
        genuine new question's leading number apart from an internal
        numbered statement line inside a "Consider the following
        statements" / "Which of the following ... 1. ... 2. ..." question,
        which is visually identical to a question-start marker but must be
        appended to the still-open question's stem instead of closing it.

        A question's real options always come after its full stem
        (including any internal numbered statements) and always match
        `OPTION_PATTERN` (a parenthesized letter, e.g. "(a)") -- a shape
        that never coincides with a numbered statement line (e.g. "1.
        ..."). So "no option line seen yet" is a safe, narrow signal that
        we're still inside the stem, not past it.
        """

        if self.current_block is None:
            return False

        return any(
            OPTION_PATTERN.match(line)
            for line in self.current_block.lines
        )

    # ---------------------------------------------------------
    # Stage-0 INDEX-harvest matching
    # ---------------------------------------------------------

    # How far ahead of the current pointer to look for a match. Kept small
    # and forward-only so a spurious match can't jump the pointer far past
    # entries that legitimately never appear cleanly in the body -- the
    # existing shape-based heading detection remains the fallback for those.
    INDEX_LOOKAHEAD = 5

    def activate_entry(self, entry: dict, position: int) -> None:
        """Apply one harvested INDEX entry to `self.context`, and advance
        `self.index_pointer` past it. Shared by both activation paths --
        text-based matching (`try_advance_index`) and page-number-based
        activation (`process_lines()`'s page-marker branch) -- so a
        subject/chapter/topic ends up identical no matter which mechanism
        happened to reach it first."""

        if entry["subject"] != self.context.subject:
            self.context.subject = entry["subject"]
            self.context.chapter = ""
            self.context.topic = ""
            self.debug(f"\nSubject : {self.context.subject}")

        if entry["kind"] == "chapter":
            self.context.chapter = entry["display"]
            self.context.topic = ""
            self.debug(f"Chapter : {entry['display']}")
        elif entry["kind"] == "topic":
            self.context.topic = entry["display"]
            self.debug(f"Topic : {entry['display']}")
        else:
            # kind == "subject" -- a zero-children subject is a terminal
            # node; the subject reset above already cleared chapter/topic.
            self.debug(f"Subject (terminal) : {entry['subject']}")

        self.last_activated_kind = entry["kind"]
        self.index_pointer = position + 1

    def try_advance_index(
        self,
        candidate_line: str,
        allow_loose_match: bool = True,
        allow_prefix_match: bool = True,
    ) -> bool:
        """Check `candidate_line` against the next few unconsumed harvested
        INDEX entries. On a confident match, advance `context.subject` (and
        reset chapter/topic on a subject change) or `context.chapter` /
        `context.topic` (for a chapter/topic-level entry) directly from the
        harvested INDEX text, and return True. Returns False (no context
        change) if nothing in the lookahead window matches, so callers can
        fall back to the pre-existing shape-based heading logic unchanged.

        `allow_loose_match=False` / `allow_prefix_match=False` progressively
        restrict matching for callers that test a much broader,
        positionally-unconstrained set of candidate lines than the default
        (both lookahead branches in `process_lines()` only ever test a line
        sitting immediately before a real question, which is already a
        strong positional signal on its own). Used by `finish_question()`'s
        `pending_heading_candidates` re-evaluation, which tests *every*
        heading-shaped line found anywhere inside a block -- confirmed two
        distinct real false-positive shapes at that broader scope:
          - loose word-overlap: "...Economic Affairs approved Bharatmala
            Pariyojana Phase-I..." (an explanation sentence, title-cased
            only because of its proper nouns) matches "Economic
            Development" purely on the shared word "economic".
          - the *prefix* rule inside `entries_match_strict` itself: a bare
            "India?" (an extremely common sentence-ending fragment) is a
            valid length->=3 prefix of "Indian Geography", incorrectly
            firing a subject change.
        Requiring exact normalized equality (both flags False) is narrow
        enough to avoid either, while still catching the real, intended
        case ("EConomiC DEvEloPmEnt" normalizes to exactly "economic
        development", an exact match, no prefix/loose reasoning needed).
        """

        if not self.index_entries or self.index_pointer >= len(self.index_entries):
            return False

        candidate_norm = normalize_entry_text(candidate_line)
        if not candidate_norm:
            return False

        window_end = min(
            self.index_pointer + self.INDEX_LOOKAHEAD, len(self.index_entries)
        )
        window = range(self.index_pointer, window_end)

        # Three passes, most confident first: exact equality, then prefix,
        # then looser word-overlap. Chapter/topic names within the same
        # subject often share generic words (e.g. "Ancient History of
        # India" / "Medieval History of India" both contain "history" and
        # "india"), so scanning a looser pass first would let a nearer,
        # weaker match preempt the correct one.
        match_index = None
        for i in window:
            if candidate_norm == self.index_entries[i]["norm"]:
                match_index = i
                break
        if match_index is None and allow_prefix_match:
            for i in window:
                if entries_match_strict(candidate_norm, self.index_entries[i]["norm"]):
                    match_index = i
                    break
        if match_index is None and allow_loose_match:
            for i in window:
                if entries_match(candidate_norm, self.index_entries[i]["norm"]):
                    match_index = i
                    break

        if match_index is None:
            return False

        # Text-based detection takes precedence whenever it succeeds --
        # this is the *only* path that can select an entry via matched
        # heading text, and it always wins regardless of what page-number
        # activation might otherwise have done, since both paths advance
        # the same shared `index_pointer` monotonically (see
        # `activate_entry` and the page-marker branch in `process_lines`).
        self.activate_entry(self.index_entries[match_index], match_index)
        return True

    def is_heading(self, line: str) -> bool:

        if not line:
            return False

        # Page markers are pure metadata (see DocumentBuilder / process_lines'
        # page-marker branch) and must never be mistaken for a heading --
        # otherwise the two-line/single-line heading lookahead in
        # process_lines() could treat a marker peeked as `next_line`/`next2`
        # as if it were real adjacent heading text.
        if parse_page_marker(line) is not None:
            return False

        if self.is_subject(line):
            return False

        if self.is_question_start(line):
            return False

        if self.is_option(line):
            return False

        if self.is_exam_line(line):
            return False

        if self.is_answer_line(line):
            return False

        if len(line) > 80:
            return False

        if line.endswith("."):
            return False

        letters = sum(ch.isalpha() for ch in line)

        if letters < 3:
            return False

        words = line.split()

        if len(words) > 8:
            return False

        uppercase = sum(
            word.isupper()
            for word in words
        )

        titlecase = sum(
            word[:1].isupper()
            for word in words
        )

        return (
            uppercase == len(words)
            or titlecase >= len(words) * 0.6
        )

    def set_heading(self, line: str):
        # Only reached when `try_advance_index()` couldn't confirm this
        # heading-shaped line against the harvested INDEX (see call sites
        # in `process_lines()`). Found during production validation: the
        # old "chapter if empty, else topic" rule let an unrelated,
        # heading-shaped prose fragment (is_heading() is a loose shape
        # check -- title-case, <=8 words, no trailing period -- and real
        # explanation sentences occasionally satisfy it) get permanently
        # locked in as `chapter` for every question until the next
        # heading-shaped line, visibly wrong for hundreds of records at a
        # time. An unmatched line is far more likely to be a genuine
        # fine-grained topic than a reliable top-level chapter name, so it
        # only ever updates `topic` now -- `chapter` is only set via a
        # confirmed INDEX match (`try_advance_index`), or is left as-is
        # (which may be empty) rather than guessed.
        self.context.topic = line

        self.debug(f"Topic : {line}")

        # ---------------------------------------------------------
    # Process One Line
    # ---------------------------------------------------------

    def process_line(self, line: str):

        # -----------------------------------------------------
        # Previous line was only:
        #
        # 37.
        #
        # Current line becomes the first line of the question.
        # -----------------------------------------------------

        if self.pending_question:

            self.start_question()

            self.current_block.lines.append(self.pending_question_number)
            self.current_block.lines.append(line)

            self.pending_question = False
            self.pending_question_number = None

            return

        # -----------------------------------------------------
        # Subject
        # -----------------------------------------------------

        if self.is_subject(line):

            self.finish_question()

            self.context.subject = line.title()
            self.context.chapter = ""
            self.context.topic = ""

            self.debug(f"\nSubject : {self.context.subject}")

            return

        # -----------------------------------------------------
        # Number only
        #
        # Example:
        #
        # 37.
        # What is latitude?
        # -----------------------------------------------------

        if self.is_question_number_only(line):

            # ---------------------------------------------------------
            # Failure Mode F2 guard: if a question is already in progress
            # and hasn't reached its options yet, this numbered line is an
            # internal statement (e.g. "2." inside "Consider the following
            # statements"), not a new question start. Fold it into the
            # still-open question's stem instead of closing it early --
            # closing here is exactly what previously produced zero-option
            # pseudo-question blocks for statements 1, 2, 3, ... .
            # ---------------------------------------------------------

            if self.current_block is not None and not self.current_block_has_options():

                if not (
                    self.current_block.lines
                    and self.current_block.lines[-1] == line
                ):
                    self.current_block.lines.append(line)

                return

            self.finish_question()

            self.pending_question = True
            self.pending_question_number = line

            return

        # -----------------------------------------------------
        # Normal question
        #
        # Example:
        #
        # 37. What is latitude?
        # -----------------------------------------------------

        if self.is_question_start(line):

            # Failure Mode F2 guard -- see the identical comment above.
            if self.current_block is not None and not self.current_block_has_options():

                if not (
                    self.current_block.lines
                    and self.current_block.lines[-1] == line
                ):
                    self.current_block.lines.append(line)

                return

            self.finish_question()

            self.start_question()

            self.current_block.lines.append(line)

            return

        # -----------------------------------------------------
        # Heading
        #
        # Any heading outside a question becomes either:
        #
        # Chapter
        # Topic
        # -----------------------------------------------------

        if self.current_block is None:

            if self.current_block is None and self.is_heading(line):

                # Stage-0 INDEX-harvest match takes priority: confirms this
                # heading-shaped line against the reliably-extracted INDEX
                # and correctly advances subject/chapter/topic even for
                # ALL-CAPS chapter dividers (which the old isupper() guard
                # below would otherwise silently discard).
                if self.try_advance_index(line):
                    return

                # Ignore section headings (ALL CAPS)
                if line.isupper():
                    self.debug(f"Section : {line}")
                    return

                # A zero-children "subject"-kind entry is a terminal node
                # -- see the identical comment in the two-line heading
                # branch of process_lines(). No unmatched heading-shaped
                # line may invent a topic for it either.
                if self.last_activated_kind == "subject":
                    return

                # Same reasoning as `set_heading()`: an unmatched
                # heading-shaped line only ever updates `topic`, never
                # `chapter` -- see the comment there.
                self.context.topic = line

                self.debug(f"Topic : {line}")

                return

        # -----------------------------------------------------
        # Inside question
        # -----------------------------------------------------

        if self.current_block:

            # Ignore duplicated blank lines

            if (
                self.current_block.lines
                and self.current_block.lines[-1] == line
            ):
                return

            # Root-cause fix for real divider text that arrives before the
            # block containing it has been closed (see the
            # `pending_heading_candidates` comment in `__init__`): record
            # this line's position for re-evaluation once the block
            # actually closes, but otherwise change nothing here -- it's
            # still appended exactly as before, so nothing about this
            # line's fate changes unless `finish_question()` later
            # confirms it against the harvested INDEX.
            if self.is_heading(line):
                self.pending_heading_candidates.append(len(self.current_block.lines))

            self.current_block.lines.append(line)

            return

        # -----------------------------------------------------
        # Ignore everything else
        # -----------------------------------------------------

        return
        # ---------------------------------------------------------
    # Parse
    # ---------------------------------------------------------

    def parse(self, document: str):

        self.question_blocks = []
        self.current_block = None
        self.pending_question = False

        self.context = ParserContext()

        lines = [
            line.strip()
            for line in document.splitlines()
            if line.strip()
        ]

        # Stage-0 INDEX harvesting: parse the document's own front-matter
        # INDEX into an ordered subject/chapter/topic reference, and find
        # where it ends. This directly fixes the root cause of the
        # subject/chapter mis-detection found during dataset validation --
        # the INDEX was previously being walked as if it were body content,
        # permanently locking `chapter` onto whichever INDEX fragment the
        # old shape-based heading detection happened to land on first.
        boundary, self.index_entries = harvest_index(
            lines, self.is_subject, self.is_question_start
        )
        self.index_pointer = 0
        self.current_page = None
        self.last_activated_kind = None

        # Only zero-children "subject"-kind entries participate in page
        # activation -- see the constructor comment for why chapter/topic
        # entries were deliberately excluded (traced regression: premature
        # firing on shared/nearby start_pages reclassified ~1,390 records).
        # A plain dict is safe here (unlike the earlier chapter/topic
        # design) since two whole *subjects* sharing the exact same
        # start_page has never been observed and would itself indicate a
        # malformed TOC; kept as a list per key anyway for uniformity with
        # how `process_lines()` already consumes it.
        self.page_activation_by_start_page = {}
        for position, entry in enumerate(self.index_entries):
            if entry["kind"] != "subject":
                continue
            start_page = entry.get("start_page")
            if start_page is not None:
                self.page_activation_by_start_page.setdefault(start_page, []).append(
                    (position, entry)
                )

        if self.index_entries:
            # Bootstrap subject/chapter/topic from the harvested INDEX
            # before any body content is processed. Without this, the very
            # first question(s) of the document (and of any subject whose
            # first real body divider doesn't precede its first question)
            # would start with an empty chapter/topic even though the INDEX
            # already tells us what they should be -- e.g. real Q1 belongs
            # to "Ancient History of India" / "Stone Age" per the INDEX,
            # even though no separate body banner repeats that immediately
            # before Q1's text.
            self.context.subject = self.index_entries[0]["subject"]
            consumed = 0
            for entry in self.index_entries[:2]:
                if entry["subject"] != self.index_entries[0]["subject"]:
                    break
                if entry["kind"] == "chapter":
                    self.context.chapter = entry["display"]
                else:
                    self.context.topic = entry["display"]
                self.last_activated_kind = entry["kind"]
                consumed += 1
            self.index_pointer = consumed

        self.process_lines(lines[boundary:])

        self.finish_question()

        return self.question_blocks

        # ---------------------------------------------------------
    # Process Complete Document
    # ---------------------------------------------------------

    def process_lines(self, lines):

        i = 0

        while i < len(lines):

            line = lines[i]

            next_line = lines[i + 1] if i + 1 < len(lines) else ""

            next2 = lines[i + 2] if i + 2 < len(lines) else ""

            # -----------------------------------------------
            # Page marker (pure metadata -- see DocumentBuilder)
            #
            # Never real content; tracks `current_page` and, whenever an
            # unconsumed harvested entry's own start_page matches it,
            # activates that entry deterministically by page number --
            # generalized across subject/chapter/topic, not specific to
            # any one of them. This is strictly a fallback: if text-based
            # matching already advanced `index_pointer` past this entry's
            # position (i.e. real heading text was found and matched first,
            # for this entry or a later one), it is left alone -- text
            # detection takes precedence whenever it succeeds. Requirement:
            # no leaking into whatever subject/chapter/topic was active on
            # the previous page (e.g. "General Geography") -- `activate_entry`
            # always resets subject/chapter/topic on a subject change, and
            # since every subsequent entry in the TOC has its own start_page,
            # reaching it naturally supersedes whatever came before, with no
            # separate "end of range" logic needed.
            # -----------------------------------------------

            page_number = parse_page_marker(line)
            if page_number is not None:
                self.current_page = page_number

                candidates = self.page_activation_by_start_page.get(page_number, [])
                for position, entry in candidates:
                    # Re-check per entry (not just once for the page): the
                    # earlier entry in this same list may have just advanced
                    # `index_pointer` past a later one that shares this
                    # start_page, and text-matching may independently have
                    # moved the pointer past some of these already.
                    if position >= self.index_pointer:
                        self.activate_entry(entry, position)

                i += 1
                continue

            # -----------------------------------------------
            # Subject
            # -----------------------------------------------

            if self.is_subject(line):

                self.finish_question()

                self.context.subject = line.title()
                self.context.chapter = ""
                self.context.topic = ""

                i += 1
                continue

            # -----------------------------------------------
            # Two-line heading
            #
            # Development of Education In
            # Modern India
            # 1.
            # -----------------------------------------------

            if (
                self.is_heading(line)
                and self.is_heading(next_line)
                and self.is_question_start(next2)
            ):

                # Try matching each physical line against the harvested
                # INDEX separately first -- `line` is often a chapter-level
                # divider (e.g. "MEDIEVAL HISTORY OF INDIA") and `next_line`
                # a topic-level one (e.g. "Muslim Invasion of India"), which
                # the harvested INDEX distinguishes but the old blind
                # concatenation below does not.
                matched_line = self.try_advance_index(line)
                matched_next = self.try_advance_index(next_line)

                # A zero-children "subject"-kind entry is a terminal node
                # by design -- its questions attach directly to the
                # subject, never to an invented chapter/topic (confirmed
                # real case: "ENVIRONMENT" is a genuine heading right after
                # Environment & Ecology activates, but it must stay
                # chapter="" / topic="").
                if not (matched_line or matched_next) and self.last_activated_kind != "subject":
                    heading = f"{line} {next_line}"
                    self.set_heading(heading)

                i += 2
                continue

            # -----------------------------------------------
            # Single-line heading
            #
            # Longitude
            # 37.
            # -----------------------------------------------

            if (
                self.is_heading(line)
                and self.is_question_start(next_line)
            ):

                matched = self.try_advance_index(line)
                if not matched and self.last_activated_kind != "subject":
                    self.set_heading(line)

                i += 1
                continue

            # -----------------------------------------------
            # Fallback
            # -----------------------------------------------

            self.process_line(line)

            i += 1

    # ---------------------------------------------------------
    # Start Question
    # ---------------------------------------------------------

    def start_question(self):

        if self.current_block is not None:
            self.finish_question()

        self.current_block = QuestionBlock(
            context=deepcopy(self.context)
        )

        # Fresh block, fresh candidate list -- `finish_question()` above
        # already drained whatever the previous block had.
        self.pending_heading_candidates = []

    # ---------------------------------------------------------
    # Finish Question
    # ---------------------------------------------------------

    def finish_question(self):

        if self.current_block is None:
            return

        # Re-evaluate every heading-shaped line that was appended while
        # this block was still open (see `pending_heading_candidates` in
        # `__init__` and the "Inside question" branch of `process_line()`)
        # against the harvested INDEX now that the block's full content is
        # known. A confident match means the line genuinely was a real
        # divider -- pull it out of the block (it's not question content)
        # and let `try_advance_index` (already called below) advance
        # subject/chapter/topic for whatever comes next. No match means
        # the line is left exactly where it already was: this is a pure
        # opportunity, never a behavior change, for the common case of a
        # line that merely happens to be heading-shaped.
        #
        # A zero-children "subject"-kind entry is a terminal node -- same
        # protection already applied at every other call site that could
        # otherwise invent structure under it (`process_line()`'s own
        # heading branch, and both lookahead branches in `process_lines()`).
        # Without some guard here, a heading-shaped line swallowed into a
        # block that closes *after* a terminal subject has already been
        # page-activated (confirmed real case: "ENVIRONMENT", swallowed
        # into the still-open previous, pre-transition question right
        # after Environment & Ecology's page marker fires but before its
        # own first question starts) could word-overlap-match some
        # unrelated later INDEX entry and incorrectly override the
        # terminal subject entirely -- not just invent a chapter/topic,
        # but hijack `context.subject` itself.
        #
        # The guard must be precise, though: it must NOT block a candidate
        # that's genuinely swallowed *within* the terminal subject's own
        # questions and represents the real, intended exit from it (e.g.
        # "Economic Development", swallowed into the still-open *last*
        # Environment & Ecology question). The distinguishing signal is
        # whether the closing block's own captured context (from when it
        # started, via `start_question()`'s `deepcopy`) already agrees
        # with the current subject: if it does (the block is genuinely
        # part of the terminal subject), a real match is a legitimate
        # transition out and must be allowed to fire; if it doesn't (the
        # block is a stale leftover from *before* the page-marker
        # transition happened), no candidate found in it may reach past a
        # transition that has already been decided by page number.
        stale_pre_transition_block = (
            self.last_activated_kind == "subject"
            and self.current_block.context.subject != self.context.subject
        )
        if self.pending_heading_candidates and not stale_pre_transition_block:
            matched_indices = {
                index
                for index in self.pending_heading_candidates
                if self.try_advance_index(
                    self.current_block.lines[index],
                    allow_loose_match=False,
                    allow_prefix_match=False,
                )
            }
            if matched_indices:
                self.current_block.lines = [
                    line
                    for i, line in enumerate(self.current_block.lines)
                    if i not in matched_indices
                ]
        self.pending_heading_candidates = []

        # Remove empty lines

        self.current_block.lines = [
            line.strip()
            for line in self.current_block.lines
            if line.strip()
        ]

        if not self.current_block.lines:

            self.current_block = None
            return

        self.debug()
        self.debug("=" * 70)
        self.debug("BLOCK CREATED")
        self.debug("=" * 70)
        self.debug(f"Subject : {self.current_block.context.subject}")
        self.debug(f"Chapter : {self.current_block.context.chapter}")
        self.debug(f"Topic   : {self.current_block.context.topic}")
        self.debug()

        for line in self.current_block.lines:
            self.debug(line)

        self.debug("=" * 70)


        if self.current_block.lines:

            first = self.current_block.lines[0]

            if first.startswith("2.") or first.startswith("3.") or first.startswith("2019."):
                print("\n" + "=" * 80)
                print("QUESTION BLOCK")
                print("=" * 80)

                for i, line in enumerate(self.current_block.lines):
                    print(f"{i:02d}: {repr(line)}")

                print("=" * 80)

        self.question_blocks.append(self.current_block)

        self.current_block = None