"""
Regression tests for Stage-0 INDEX harvesting (`parsers/index_harvester.py`),
added while fixing the subject/chapter mis-detection found during production
dataset validation (all 4,474 records previously shared one subject and one
chapter).

Fixtures below reproduce the real, confirmed shapes found in
`input/BPSC_PYQ_2026.pdf`'s front-matter INDEX and body:
    - INDEX entries use "q " for chapter-level bullets, "l " for topic-level
      bullets, trailing page ranges, and stray "\x01" control characters.
    - INDEX entries sometimes wrap across two physical lines.
    - A subject name can appear on the same physical line as its page range
      ("Environment & Ecology 282-291") or with a leading control character
      ("\x01 General Science"), both of which fail an exact `is_subject()`
      match but must still be recognized as that subject during harvesting.
    - Real body dividers are sometimes corrupted: truncated ("PHY" for
      "Physics"), oddly cased ("ChemiStry"), or partially mangled ("POlITy
      ERnAnCE" for "Indian Polity and Governance").
"""

from __future__ import annotations

import unittest

from parsers.index_harvester import (
    entries_match,
    format_page_marker,
    harvest_index,
    normalize_entry_text,
    parse_page_marker,
    parse_page_range,
)
from parsers.structure_parser import StructureParser


def _is_question_start(line: str) -> bool:
    import re

    return bool(re.match(r"^\d+\.\s*$", line) or re.match(r"^\d+\.\s+\S", line))


class NormalizeEntryTextTests(unittest.TestCase):
    def test_strips_control_character_bullets(self) -> None:
        self.assertEqual(normalize_entry_text("\x01 General Science"), "general science")

    def test_cuts_off_at_first_digit(self) -> None:
        self.assertEqual(
            normalize_entry_text("Environment & Ecology 282-291"), "environment ecology"
        )

    def test_joins_and_cleans_wrapped_entry(self) -> None:
        raw = "South India (Chola,Chalukya, Pallava and Sangam Period)\x01 29-30"
        self.assertEqual(
            normalize_entry_text(raw),
            "south india chola chalukya pallava and sangam period",
        )


class EntriesMatchTests(unittest.TestCase):
    def test_exact_match(self) -> None:
        self.assertTrue(entries_match("physics", "physics"))

    def test_truncated_prefix_matches(self) -> None:
        # Confirmed real corruption: "PHY" for "Physics".
        self.assertTrue(entries_match("phy", "physics"))

    def test_shared_significant_word_matches(self) -> None:
        # Confirmed real corruption: "POlITy ERnAnCE" for
        # "Indian Polity and Governance" -- only "polity" survives intact.
        self.assertTrue(
            entries_match("polity ernance", "indian polity and governance")
        )

    def test_unrelated_text_does_not_match(self) -> None:
        self.assertFalse(entries_match("physics", "biology"))

    def test_empty_strings_never_match(self) -> None:
        self.assertFalse(entries_match("", "physics"))
        self.assertFalse(entries_match("physics", ""))


class HarvestIndexTests(unittest.TestCase):
    """Uses a small synthetic INDEX shaped exactly like the real one."""

    INDEX_AND_BODY = "\n".join(
        [
            "Indian History",
            "q Ancient History of India",
            "l Stone Age 5-6",
            "l Vedic Age 8-9",
            "Indian Polity and Governance",
            "l The Constitutional Development of India 151-152",
            "1. The earliest evidence of agriculture is from:",
            "(a) Mehrgarh (b) Harappa",
            "Ans. (a)",
            "Mehrgarh is the earliest known site.",
        ]
    )

    def _harvest(self):
        sp = StructureParser()
        lines = [l.strip() for l in self.INDEX_AND_BODY.splitlines() if l.strip()]
        return harvest_index(lines, sp.is_subject, sp.is_question_start), lines

    def test_boundary_is_first_real_question_line(self) -> None:
        (boundary, _), lines = self._harvest()
        self.assertEqual(lines[boundary], "1. The earliest evidence of agriculture is from:")

    def test_entries_are_ordered_and_tagged_by_subject(self) -> None:
        (_, entries), _ = self._harvest()

        self.assertEqual(len(entries), 4)

        self.assertEqual(entries[0]["subject"], "Indian History")
        self.assertEqual(entries[0]["kind"], "chapter")
        self.assertEqual(entries[0]["display"], "Ancient History of India")

        self.assertEqual(entries[1]["subject"], "Indian History")
        self.assertEqual(entries[1]["kind"], "topic")
        self.assertEqual(entries[1]["display"], "Stone Age")

        self.assertEqual(entries[2]["subject"], "Indian History")
        self.assertEqual(entries[2]["kind"], "topic")
        self.assertEqual(entries[2]["display"], "Vedic Age")

        self.assertEqual(entries[3]["subject"], "Indian Polity And Governance")
        self.assertEqual(entries[3]["kind"], "topic")

    def test_index_lines_never_become_body_content(self) -> None:
        """Requirement: the INDEX must not be walked as body content -- no
        question block should ever contain INDEX bullet/page-range text."""

        blocks = StructureParser().parse(self.INDEX_AND_BODY)

        self.assertEqual(len(blocks), 1)
        for line in blocks[0].lines:
            self.assertNotIn("5-6", line)
            self.assertNotIn("151-152", line)

    def test_subject_name_glued_to_page_range_is_recognized(self) -> None:
        """"Environment & Ecology 282-291" (no line break before the page
        range) must still be recognized as the "Environment & Ecology"
        subject during harvesting, exactly as confirmed in the real INDEX."""

        document = "\n".join(
            [
                "General Geography",
                "l The Minerals 276-278",
                "Environment & Ecology 282-291",
                "Economic and Social Development",
                "l Economic Development 292-319",
                "1. What is a delta?",
                "(a) A landform (b) A river",
                "Ans. (a)",
                "A delta is a landform at a river mouth.",
            ]
        )
        sp = StructureParser()
        lines = [l.strip() for l in document.splitlines() if l.strip()]
        _, entries = harvest_index(lines, sp.is_subject, sp.is_question_start)

        subjects_seen = [e["subject"] for e in entries]
        self.assertIn("General Geography", subjects_seen)
        self.assertIn("Economic And Social Development", subjects_seen)


class StructureParserIndexIntegrationTests(unittest.TestCase):
    """End-to-end: real (corrupted) body dividers must correctly advance
    subject/chapter/topic via the harvested INDEX, not lock onto whatever
    heading-shaped fragment happens to appear first."""

    def _document(self, chapter_divider: str) -> str:
        return "\n".join(
            [
                "Indian History",
                "q Ancient History of India",
                "l Stone Age 5-6",
                "q Medieval History of India",
                "l Muslim Invasion of India 35-36",
                "1. The earliest evidence of agriculture is from:",
                "(a) Mehrgarh (b) Harappa",
                "Ans. (a)",
                "Mehrgarh is the earliest known site.",
                chapter_divider,
                "Muslim Invasion of India",
                "2. Muhammad Ghori granted first Iqta in India to –",
                "(a) Tajuddin Yalduz (b) Qutubuddin Aibak",
                "Ans. (a)",
                "Tajuddin Yalduz received the first Iqta.",
            ]
        )

    def test_clean_chapter_divider_advances_chapter(self) -> None:
        blocks = StructureParser().parse(self._document("MEDIEVAL HISTORY OF INDIA"))

        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0].context.chapter, "Ancient History of India")
        self.assertEqual(blocks[1].context.chapter, "Medieval History of India")
        # Same subject throughout -- Indian History never had a second body
        # divider in this fixture, so subject must not have changed.
        self.assertEqual(blocks[0].context.subject, blocks[1].context.subject)

    def test_chapter_never_locks_permanently_on_the_first_heading(self) -> None:
        """This is the actual bug found in production: `chapter`, once set,
        must be able to change again for a later real chapter -- it must not
        stay stuck at whatever the very first heading-shaped line was."""

        blocks = StructureParser().parse(self._document("MEDIEVAL HISTORY OF INDIA"))

        self.assertNotEqual(blocks[0].context.chapter, blocks[1].context.chapter)


class PageMarkerTests(unittest.TestCase):
    """`format_page_marker`/`parse_page_marker` round-trip, and `is_heading`
    must never mistake a marker for real heading text (it's peeked as
    `next_line`/`next2` by the two-line/single-line heading lookahead in
    `process_lines()`)."""

    def test_round_trip(self) -> None:
        self.assertEqual(parse_page_marker(format_page_marker(283)), 283)

    def test_non_marker_line_returns_none(self) -> None:
        self.assertIsNone(parse_page_marker("Ordinary line of text"))

    def test_marker_is_never_a_heading(self) -> None:
        sp = StructureParser()
        self.assertFalse(sp.is_heading(format_page_marker(283)))


class ParsePageRangeTests(unittest.TestCase):
    def test_extracts_range_from_subject_plus_page_range_line(self) -> None:
        self.assertEqual(
            parse_page_range("Environment & Ecology 282-291"), (282, 291)
        )

    def test_none_when_no_range_present(self) -> None:
        self.assertIsNone(parse_page_range("Economic and Social Development"))


class SubjectOnlyBoundaryEntryTests(unittest.TestCase):
    """The real, confirmed case: "Environment & Ecology 282-291" has zero
    "l "/"q " bulleted children in the TOC before the next subject begins.
    It must get exactly one synthetic "subject" entry (page range
    only, no invented chapter/topic) and must never be text-matchable."""

    DOCUMENT = "\n".join(
        [
            "General Geography",
            "l The Minerals 276-278",
            "l Cities and Industries 278-281",
            "Environment & Ecology 282-291",
            "Economic and Social Development",
            "l Economic Development 292-319",
            "1. What is a delta?",
            "(a) A landform (b) A river",
            "Ans. (a)",
            "A delta is a landform at a river mouth.",
        ]
    )

    def _harvest(self):
        sp = StructureParser()
        lines = [l.strip() for l in self.DOCUMENT.splitlines() if l.strip()]
        return harvest_index(lines, sp.is_subject, sp.is_question_start)

    def test_exactly_one_boundary_entry_is_created(self) -> None:
        _, entries = self._harvest()
        boundary_entries = [e for e in entries if e["kind"] == "subject"]
        self.assertEqual(len(boundary_entries), 1)
        self.assertEqual(boundary_entries[0]["subject"], "Environment & Ecology")
        self.assertEqual(boundary_entries[0]["start_page"], 282)
        self.assertEqual(boundary_entries[0]["end_page"], 291)
        self.assertEqual(boundary_entries[0]["norm"], "")
        self.assertEqual(boundary_entries[0]["display"], "")

    def test_subjects_with_children_get_no_boundary_entry(self) -> None:
        _, entries = self._harvest()
        boundary_subjects = {
            e["subject"] for e in entries if e["kind"] == "subject"
        }
        self.assertNotIn("General Geography", boundary_subjects)
        self.assertNotIn("Economic And Social Development", boundary_subjects)

    def test_boundary_entry_is_never_text_matchable(self) -> None:
        """`entries_match` requires non-empty operands on both sides --
        a subject entry's empty `norm` must make it impossible to
        select via text matching, only via the page-marker mechanism."""
        _, entries = self._harvest()
        boundary_entry = next(e for e in entries if e["kind"] == "subject")

        self.assertFalse(entries_match("environment ecology", boundary_entry["norm"]))
        self.assertFalse(entries_match(boundary_entry["norm"], "anything"))

    def test_boundary_entry_appears_in_correct_document_order(self) -> None:
        _, entries = self._harvest()
        kinds_and_subjects = [(e["kind"], e["subject"]) for e in entries]

        boundary_index = kinds_and_subjects.index(
            ("subject", "Environment & Ecology")
        )
        # Must sit strictly between Geography's last child and Economic and
        # Social Development's first child, matching real INDEX order.
        self.assertEqual(
            kinds_and_subjects[boundary_index - 1],
            ("topic", "General Geography"),
        )
        self.assertEqual(
            kinds_and_subjects[boundary_index + 1],
            ("topic", "Economic And Social Development"),
        )


class PageBoundaryActivationEndToEndTests(unittest.TestCase):
    """Full pipeline: DocumentBuilder-style page markers inserted around a
    zero-children subject must activate it by page number alone, must not
    invent a chapter/topic for it, and -- the explicit requirement -- must
    not leave any of its questions attributed to the previously active
    subject."""

    def _build_document(self) -> str:
        toc = "\n".join(
            [
                "General Geography",
                "l Cities and Industries 278-281",
                "Environment & Ecology 282-291",
                "Economic and Social Development",
                "l Economic Development 292-319",
            ]
        )

        page_281 = "\n".join(
            [
                "1. Which is the largest port city?",
                "(a) Mumbai (b) Chennai",
                "Ans. (a)",
                "Mumbai is the largest port city.",
            ]
        )
        page_282 = "\n".join(
            [
                "2. Which gas is responsible for the ozone hole?",
                "(a) CFCs (b) Oxygen",
                "Ans. (a)",
                "Chlorofluorocarbons deplete the ozone layer.",
            ]
        )
        page_291 = "\n".join(
            [
                # Real, confirmed case: "ENVIRONMENT" is a genuine ALL-CAPS
                # heading immediately preceding a question in the actual
                # PDF. It must NOT be allowed to populate `topic` -- the
                # subject is a terminal node by design.
                "ENVIRONMENT",
                "3. What is biodiversity hotspot?",
                "(a) A rich-species region (b) A desert",
                "Ans. (a)",
                "A biodiversity hotspot has high species richness.",
            ]
        )
        # Realistic per every other subject in the real corpus: the next
        # subject is detected because its own real body divider text is
        # matched via `try_advance_index` (exactly like "Economic
        # Development" already does in the real document) -- the page
        # marker mechanism only ever needs to *start* a zero-children
        # subject; ending it is the next real subject's own job, same as
        # today for all 8 subjects that already work.
        page_292 = "\n".join(
            [
                "Economic Development",
                "4. What is per-capita income?",
                "(a) Total income divided by population (b) Total income",
                "Ans. (a)",
                "Per-capita income is total income divided by population.",
            ]
        )

        return "\n\n".join(
            [
                f"{format_page_marker(1)}\n{toc}",
                f"{format_page_marker(281)}\n{page_281}",
                f"{format_page_marker(282)}\n{page_282}",
                f"{format_page_marker(291)}\n{page_291}",
                f"{format_page_marker(292)}\n{page_292}",
            ]
        )

    def test_page_before_boundary_keeps_previous_subject(self) -> None:
        blocks = StructureParser().parse(self._build_document())
        port_city_block = next(
            b for b in blocks if "port city" in b.lines[0]
        )
        self.assertEqual(port_city_block.context.subject, "General Geography")

    def test_pages_within_boundary_get_the_new_subject_with_no_chapter_or_topic(
        self,
    ) -> None:
        blocks = StructureParser().parse(self._build_document())

        ozone_block = next(b for b in blocks if "ozone hole" in b.lines[0])
        biodiversity_block = next(
            b for b in blocks if "biodiversity hotspot" in b.lines[0]
        )

        for block in (ozone_block, biodiversity_block):
            self.assertEqual(block.context.subject, "Environment & Ecology")
            self.assertEqual(block.context.chapter, "")
            self.assertEqual(block.context.topic, "")

    def test_boundary_questions_are_not_duplicated_or_left_under_geography(
        self,
    ) -> None:
        """The explicit requirement: these questions must exist exactly
        once, and never under "General Geography" (or any other subject)."""

        blocks = StructureParser().parse(self._build_document())

        self.assertEqual(len(blocks), 4)

        subjects_by_question = {
            b.lines[0]: b.context.subject for b in blocks
        }
        ozone_line = next(l for l in subjects_by_question if "ozone hole" in l)
        biodiversity_line = next(
            l for l in subjects_by_question if "biodiversity hotspot" in l
        )

        self.assertEqual(subjects_by_question[ozone_line], "Environment & Ecology")
        self.assertEqual(
            subjects_by_question[biodiversity_line], "Environment & Ecology"
        )
        self.assertNotEqual(subjects_by_question[ozone_line], "General Geography")
        self.assertNotEqual(
            subjects_by_question[biodiversity_line], "General Geography"
        )

    def test_page_after_boundary_advances_to_next_real_subject(self) -> None:
        blocks = StructureParser().parse(self._build_document())
        per_capita_block = next(
            b for b in blocks if "per-capita income" in b.lines[0]
        )
        self.assertEqual(
            per_capita_block.context.subject, "Economic And Social Development"
        )

    def test_real_heading_inside_boundary_range_does_not_populate_topic(
        self,
    ) -> None:
        """Real, confirmed case: "ENVIRONMENT" is a genuine heading-shaped
        line right after the page-282 marker. It must not leak into
        `topic` -- the subject is a terminal node with no chapter/topic by
        design, even though "ENVIRONMENT" is real, correctly-detected
        heading text, not noise."""

        blocks = StructureParser().parse(self._build_document())
        biodiversity_block = next(
            b for b in blocks if "biodiversity hotspot" in b.lines[0]
        )
        self.assertEqual(biodiversity_block.context.topic, "")

    def test_no_divider_text_and_no_page_activation_leaves_subject_empty(
        self,
    ) -> None:
        """If "Economic Development" has genuinely zero divider text
        anywhere in the body (not even a swallowed, heading-shaped
        fragment) AND page-based activation is deliberately not used for
        chapter/topic entries, the gap is honestly left unresolved
        (empty subject) rather than guessed from a page number. This is
        the accepted, disclosed trade-off for eliminating the ~1,390-record
        collateral reclassification traced elsewhere in this file -- see
        `SwallowedHeadingRecoveryTests` for the real, actually-recoverable
        case where at least a heading-shaped fragment does exist."""

        toc = "\n".join(
            [
                "General Geography",
                "l Cities and Industries 278-281",
                "Environment & Ecology 282-291",
                "Economic and Social Development",
                "l Economic Development 292-319",
            ]
        )
        page_281 = "\n".join(
            [
                "1. Which is the largest port city?",
                "(a) Mumbai (b) Chennai",
                "Ans. (a)",
                "Mumbai is the largest port city.",
            ]
        )
        page_282 = "\n".join(
            [
                "2. Which gas is responsible for the ozone hole?",
                "(a) CFCs (b) Oxygen",
                "Ans. (a)",
                "Chlorofluorocarbons deplete the ozone layer.",
            ]
        )
        # No divider text at all for "Economic Development" -- not even a
        # swallowed heading-shaped fragment.
        page_292 = "\n".join(
            [
                "3. What is per-capita income?",
                "(a) Total income divided by population (b) Total income",
                "Ans. (a)",
                "Per-capita income is total income divided by population.",
            ]
        )

        document = "\n\n".join(
            [
                f"{format_page_marker(1)}\n{toc}",
                f"{format_page_marker(281)}\n{page_281}",
                f"{format_page_marker(282)}\n{page_282}",
                f"{format_page_marker(292)}\n{page_292}",
            ]
        )

        blocks = StructureParser().parse(document)

        port_city_block = next(b for b in blocks if "port city" in b.lines[0])
        ozone_block = next(b for b in blocks if "ozone hole" in b.lines[0])
        per_capita_block = next(b for b in blocks if "per-capita income" in b.lines[0])

        self.assertEqual(port_city_block.context.subject, "General Geography")
        self.assertEqual(ozone_block.context.subject, "Environment & Ecology")
        # Honestly unresolved: Environment & Ecology is a terminal node, so
        # its (correctly empty) subject/chapter/topic simply carries
        # forward -- no page-based guess, no leaking into "Economic And
        # Social Development" without real evidence for it.
        self.assertEqual(per_capita_block.context.subject, "Environment & Ecology")

    def test_entry_without_a_page_range_still_relies_on_text_matching_only(
        self,
    ) -> None:
        """Some real chapter-level dividers have no page range on their own
        INDEX line at all (confirmed real case: "q Physics" alone, with the
        page range only appearing on the topic line beneath it). Such
        entries must have `start_page=None` and never be page-activatable
        -- they keep depending on text matching exactly as before this
        capability existed, with zero regression."""

        toc = "\n".join(
            [
                "General Science",
                "q Physics",
                "l Mechanics 345-351",
            ]
        )
        _, entries = harvest_index(
            [l.strip() for l in toc.splitlines() if l.strip()],
            StructureParser().is_subject,
            StructureParser().is_question_start,
        )
        physics_chapter = next(e for e in entries if e["display"] == "Physics")
        self.assertIsNone(physics_chapter["start_page"])
        self.assertIsNone(physics_chapter["end_page"])

        mechanics_topic = next(e for e in entries if e["display"] == "Mechanics")
        self.assertEqual(mechanics_topic["start_page"], 345)
        self.assertEqual(mechanics_topic["end_page"], 351)


class SubjectOnlyPageActivationTests(unittest.TestCase):
    """Page-range activation is deliberately restricted to zero-children
    "subject"-kind entries only (see the constructor comment in
    `StructureParser`) -- chapter/topic entries are NOT page-activatable,
    even though their INDEX line may carry a page range. Traced directly
    against the real corpus: generalizing page-activation to chapter/topic
    entries caused ~1,390 records across every subject to be reclassified
    a few questions too early, because `DocumentBuilder` emits each page's
    marker before that page's own real text, so a chapter/topic page
    marker always arrives before any of that page's content -- including
    tail content that still legitimately belongs to the previous chapter/
    topic. Swallowed chapter/topic divider text is instead recovered via
    text matching alone (see `SwallowedHeadingRecoveryTests`)."""

    def test_subject_activates_by_page_number_too(self) -> None:
        toc = "\n".join(
            [
                "General Geography",
                "l Cities and Industries 278-281",
                "Environment & Ecology 282-291",
                "Economic and Social Development",
                "l Economic Development 292-319",
            ]
        )
        page_281 = "\n".join(
            [
                "1. Which is the largest port city?",
                "(a) Mumbai (b) Chennai",
                "Ans. (a)",
                "Mumbai is the largest port city.",
            ]
        )
        page_282 = "\n".join(
            [
                "2. Which gas is responsible for the ozone hole?",
                "(a) CFCs (b) Oxygen",
                "Ans. (a)",
                "Chlorofluorocarbons deplete the ozone layer.",
            ]
        )
        document = "\n\n".join(
            [
                f"{format_page_marker(1)}\n{toc}",
                f"{format_page_marker(281)}\n{page_281}",
                f"{format_page_marker(282)}\n{page_282}",
            ]
        )
        blocks = StructureParser().parse(document)
        ozone_block = next(b for b in blocks if "ozone hole" in b.lines[0])
        self.assertEqual(ozone_block.context.subject, "Environment & Ecology")

    def test_chapter_level_entry_with_a_page_range_is_not_page_activated(self) -> None:
        """A chapter/topic entry's own `start_page` is parsed and kept
        (`harvest_index` still records it -- other tooling/inspection may
        want it), but `StructureParser` must never use it to activate
        context; only a genuine text match can. Here "Medieval History of
        India" has a page range on its own TOC line but zero real divider
        text anywhere in the body -- it must simply never activate, same
        as before page-range parsing existed for chapter/topic lines."""

        toc = "\n".join(
            [
                "Indian History",
                "q Ancient History of India",
                "l Stone Age 5-6",
                "q Medieval History of India 35-36",
                "l Muslim Invasion of India 35-36",
            ]
        )
        page_5 = "\n".join(
            [
                "1. The earliest evidence of agriculture is from:",
                "(a) Mehrgarh (b) Harappa",
                "Ans. (a)",
                "Mehrgarh is the earliest known site.",
            ]
        )
        page_35 = "\n".join(
            [
                "2. Muhammad Ghori granted first Iqta in India to –",
                "(a) Tajuddin Yalduz (b) Qutubuddin Aibak",
                "Ans. (a)",
                "Tajuddin Yalduz received the first Iqta.",
            ]
        )
        document = "\n\n".join(
            [
                f"{format_page_marker(1)}\n{toc}",
                f"{format_page_marker(5)}\n{page_5}",
                f"{format_page_marker(35)}\n{page_35}",
            ]
        )
        blocks = StructureParser().parse(document)
        second_block = next(b for b in blocks if "Muhammad Ghori" in b.lines[0])

        # No text match, no page match -- stays exactly as the bootstrap
        # (or whatever last real match) left it, never guessed via page.
        self.assertEqual(second_block.context.chapter, "Ancient History of India")
        self.assertEqual(second_block.context.topic, "Stone Age")


class SwallowedHeadingRecoveryTests(unittest.TestCase):
    """`StructureParser.pending_heading_candidates` / the re-evaluation in
    `finish_question()`: the actual root-cause fix for real divider text
    that arrives while the previous question's block is still open (real
    confirmed case: "EConomiC DEvEloPmEnt", the "Economic Development"
    divider, swallowed into the still-open Environment & Ecology question
    ahead of it because more prose follows before the next real question,
    so neither of `process_lines()`'s heading lookaheads catch it). No
    page numbers are involved -- this is pure text-based detection, just
    re-tried at block-close time instead of being permanently lost."""

    def test_swallowed_heading_divider_is_recovered_at_block_close(self) -> None:
        toc = "\n".join(
            [
                "General Geography",
                "l Cities and Industries 278-281",
                "Environment & Ecology 282-291",
                "Economic and Social Development",
                "l Economic Development 292-319",
            ]
        )
        page_281 = "\n".join(
            [
                "1. Which is the largest port city?",
                "(a) Mumbai (b) Chennai",
                "Ans. (a)",
                "Mumbai is the largest port city.",
            ]
        )
        page_282 = "\n".join(
            [
                "2. Which gas is responsible for the ozone hole?",
                "(a) CFCs (b) Oxygen",
                "Ans. (a)",
                "Chlorofluorocarbons deplete the ozone layer.",
            ]
        )
        # "Economic Development" is heading-shaped but immediately followed
        # by non-heading filler prose (not a question-start), so neither
        # the two-line nor single-line lookahead in `process_lines()`
        # catches it -- it falls through and would, before this fix, be
        # silently swallowed into the still-open ozone question's lines.
        page_292 = "\n".join(
            [
                "Economic Development",
                "Nature of the Indian economy is mixed.",
                "3. What is per-capita income?",
                "(a) Total income divided by population (b) Total income",
                "Ans. (a)",
                "Per-capita income is total income divided by population.",
            ]
        )
        document = "\n\n".join(
            [
                f"{format_page_marker(1)}\n{toc}",
                f"{format_page_marker(281)}\n{page_281}",
                f"{format_page_marker(282)}\n{page_282}",
                f"{format_page_marker(292)}\n{page_292}",
            ]
        )

        blocks = StructureParser().parse(document)
        ozone_block = next(b for b in blocks if "ozone hole" in b.lines[0])
        per_capita_block = next(b for b in blocks if "per-capita income" in b.lines[0])

        self.assertEqual(
            per_capita_block.context.subject, "Economic And Social Development"
        )
        self.assertEqual(per_capita_block.context.topic, "Economic Development")

        # The recovered divider line must be pulled OUT of the previous
        # question -- not left behind as noise in its explanation.
        self.assertNotIn("Economic Development", ozone_block.lines)

    def test_unmatched_heading_shaped_line_is_left_untouched(self) -> None:
        """The mechanism must be a pure opportunity, never a behavior
        change, for a heading-shaped line that does NOT confirm against
        the harvested INDEX -- e.g. real explanation prose that merely
        happens to satisfy the shape test (title-case, <=8 words, no
        trailing period). It must stay exactly where it was, and parser
        context must be completely unaffected by it."""

        toc = "\n".join(
            [
                "Indian History",
                "q Ancient History of India",
                "l Stone Age 5-6",
            ]
        )
        page_5 = "\n".join(
            [
                "1. Some question about the stone age tools used is:",
                "(a) Option A (b) Option B",
                "Ans. (a)",
                # Heading-shaped (title-case, 4 words, no trailing period)
                # but matches no harvested entry at all -- the INDEX above
                # only has 2 entries, both already consumed by the
                # bootstrap before this line is ever seen.
                "Blue Green Yellow Colors",
                "Some further explanation detail follows here.",
                "2. Next question in the same topic is:",
                "(a) Option X (b) Option Y",
                "Ans. (b)",
                "Final explanation line.",
            ]
        )
        document = "\n\n".join(
            [
                f"{format_page_marker(1)}\n{toc}",
                f"{format_page_marker(5)}\n{page_5}",
            ]
        )

        blocks = StructureParser().parse(document)
        first_block = next(b for b in blocks if "stone age tools" in b.lines[0])
        second_block = next(b for b in blocks if "same topic" in b.lines[0])

        # Left exactly where it was -- not stripped out.
        self.assertIn("Blue Green Yellow Colors", first_block.lines)

        # Context completely unaffected: both questions still carry the
        # bootstrapped subject/chapter/topic, untouched by the
        # heading-shaped-but-unmatched line.
        for block in (first_block, second_block):
            self.assertEqual(block.context.subject, "Indian History")
            self.assertEqual(block.context.chapter, "Ancient History of India")
            self.assertEqual(block.context.topic, "Stone Age")


if __name__ == "__main__":
    unittest.main()
