"""
PHASE 8: Create & Render Pilot New Original Storybooks (Stage 1+, Stage 4, and Stage 6)
Demonstrates ALL THREE visually calibrated ORT format tiers:
  1. Stage 1+ (12p · 475.7x543.6 pt · Full-bleed top illus + Infant Sans + alternating outer page numbers)
  2. Stage 4  (20p · 472.8x543.6 pt · Full-bleed top illus + Mid Infant Sans + alternating outer page numbers)
  3. Stage 6  (12p compact demo · 464.4x611.5 pt · Inset margined illus + Georgia Book Serif + 22pt first-line indent)
"""

import json
import sys
from pathlib import Path

PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")
sys.path.insert(0, str(PROJECT_DIR / "renderer"))
from pdf_renderer import render_book  # noqa: E402


def build_stage1p_pilot():
    story_pages = [
        (1, "Mina has a red kite.", "Sunny park lawn. Mina holds a bright red diamond kite."),
        (2, "Leo has a blue ball.", "Leo bounces a shiny blue rubber ball beside Mina."),
        (3, "Look! The wind is up.", "Tree leaves flutter sideways. Mina points at the sky."),
        (4, "Run, Mina, run!", "Mina sprints across the grass as the kite lifts off."),
        (5, "Up goes the kite!", "The red kite climbs above the trees while Leo cheers."),
        (6, "Oh no! It is in the tree!", "The kite tail catches on a low oak branch."),
        (7, "Dad can help.", "Dad arrives with a long wooden pole and frees the kite."),
        (8, "The kite can fly again!", "Mina, Leo, and Dad watch the red kite soar."),
    ]
    pages = [
        {
            "pdf_page_index": 1, "printed_page_number": None, "page_role": "cover",
            "layout_template_id": "COVER_STANDARD",
            "illustration_prompt": "Full-bleed sunny hillside scene: Mina and Leo laughing while a bright red diamond kite flies in the blue sky.",
            "illustration_asset_path": None,
            "slots": {
                "series_brand": "Dugongbooks Readers",
                "stage_badge": "Stage 1+",
                "book_title": "Mina and the Red Kite",
                "author_credit": "Series created by Hana Park and Dugongbooks Studio",
            },
        },
        {
            "pdf_page_index": 2, "printed_page_number": None, "page_role": "reading_guide",
            "layout_template_id": "READING_GUIDE_STANDARD",
            "illustration_prompt": None, "illustration_asset_path": None,
            "slots": {
                "guide_title": "Written by Hana Park\nIllustrated by Dugongbooks Studio",
                "before_reading": "BEFORE READING\nTalk together\n• Look at the cover and read the title together.\n• Ask: Have you ever flown a kite on a windy day?\n• Look through the pictures and talk about what happens.",
                "about_the_words": "About the words in this book\n• Sound out and blend:\n  red   run   up   can   dad\n• High-frequency words:\n  the   a   is   in   it   has   look   no",
                "during_reading": "DURING READING\nEnjoy the story together. If your child needs support:\n• Point from left to right under each word.\n• Model sounding out new words.\n• Use the pictures to talk about the story.",
            },
        },
    ]
    for story_num, caption, prompt in story_pages:
        pages.append({
            "pdf_page_index": story_num + 2, "printed_page_number": story_num,
            "page_role": "story_page", "layout_template_id": "STORY_PAGE_EARLY",
            "illustration_prompt": prompt, "illustration_asset_path": None,
            "slots": {"story_caption": caption},
        })
    pages.append({
        "pdf_page_index": 11, "printed_page_number": None, "page_role": "after_reading",
        "layout_template_id": "AFTER_READING_STANDARD",
        "illustration_prompt": None, "illustration_asset_path": None,
        "slots": {
            "comprehension_questions": "AFTER READING\n• Look back at the pictures and retell what happened first, next, and last.\n• Ask: Where did the red kite get stuck?\n• Ask: How did Dad help Mina?",
            "copyright_notice": "Text © Hana Park 2026\nIllustrations © Dugongbooks Studio 2026\nIndependent Blueprint Pilot Edition\n\nAll rights reserved. Created strictly from verified structural specifications.",
            "followup_activity": "TEACHERS & PARENTS:\nDraw your own kite and write two words to describe it (e.g. 'big blue kite').",
        },
    })
    pages.append({
        "pdf_page_index": 12, "printed_page_number": None, "page_role": "end_matter",
        "layout_template_id": "END_MATTER_STANDARD",
        "illustration_prompt": None, "illustration_asset_path": None,
        "slots": {
            "series_brand": "Dugongbooks Readers",
            "stage_badge": "Stage 1+",
            "book_band": "Book Band 1 Pink",
            "book_title": "Mina and the Red Kite",
            "book_summary": "The wind carries Mina's red kite into a tall tree.",
            "vocabulary_list": "Dugongbooks Stage 1+\nFirst Sentences\n\nMina and the Red Kite\nLeo's Blue Ball\nThe Sunny Park\nRainy Day Boots\nPicnic on the Hill",
            "publisher_mark": "DUGONGBOOKS PRESS\nIndependent Format Reproduction Pilot · Stage 1+ (475.7 × 543.6 pt)",
        },
    })
    return {
        "schema_version": "2.0", "creation_mode": "new_original_creation",
        "book_id": "NEW_S1P_PILOT_001_MINA_AND_THE_RED_KITE",
        "target_stage_id": "STAGE_1_PLUS", "reference_template_profile": "STAGE_1_PLUS_12P_CALIBRATED",
        "title": "Mina and the Red Kite", "subtitle": None,
        "brand_series_name": "Dugongbooks Readers", "author": "Hana Park", "illustrator": "Dugongbooks Studio",
        "learning_objectives": ["High-frequency sight words", "Picture-caption matching", "Simple story sequence"],
        "page_count": 12, "geometry": {"width_pt": 475.7, "height_pt": 543.6},
        "characters": [
            {"name": "Mina", "appearance": "6-year-old girl in yellow raincoat", "role": "protagonist", "signature_props": ["red kite"]},
            {"name": "Leo", "appearance": "5-year-old boy in green cap", "role": "friend", "signature_props": ["blue ball"]},
            {"name": "Dad", "appearance": "Tall father in navy sweater", "role": "helper", "signature_props": ["wooden pole"]},
        ],
        "pages": pages,
    }


def build_stage4_pilot():
    story_pages = [
        (1, "Rain tapped on the window.\nSora and Jun stayed inside.", "Rainy living room. Sora and Jun watch the rain."),
        (2, '"Let us tidy the attic," said Aunt Mei.\n"You might find an old game."', "Aunt Mei points toward the wooden attic stairs."),
        (3, "Sora climbed the creaking stairs.\nJun followed with a flashlight.", "Cozy attic stairs bathed in soft skylight."),
        (4, "The attic was full of neat boxes,\nold coats, and picture frames.", "Wide view of the organized vintage attic."),
        (5, '"Look behind that blue trunk!"\nwhispered Jun. Something shone.', "Jun shines his flashlight on brass behind a trunk."),
        (6, "Sora pulled out a small brass lantern\nwith colored glass panels.", "Sora lifts a glowing antique brass lantern."),
        (7, '"What is inside?" asked Jun.\nA folded note lay under the lid.', "Close-up of the open lantern revealing a cream note."),
        (8, "Sora opened the folded paper.\nIt was a map of their garden!", "Sora and Jun study a hand-drawn garden map."),
        (9, '"Look at the star under the maple tree,"\nsaid Sora. "Who drew this?"', "Sora points to a drawn star beside a maple tree."),
        (10, "They hurried downstairs to Aunt Mei.\nShe laughed when she saw the map.", "Kitchen table. Aunt Mei smiles holding the map."),
        (11, '"I drew that when I was your age!"\nsaid Aunt Mei. "I hid a time capsule."', "Aunt Mei shares her childhood story."),
        (12, "Just then, the rain stopped and\na bright rainbow lit the backyard.", "Sunlight and a rainbow appear over the wet lawn."),
        (13, "They put on their boots and walked\nstraight to the big maple tree.", "All three walk across the lawn in rain boots."),
        (14, "Jun spotted a flat stepping stone\nright where the star was marked.", "Jun kneels beside a mossy stepping stone."),
        (15, "Under the stone sat a sealed tin\nwith glass marbles and a tiny boat.", "Open tin box holding marbles and a wooden boat."),
        (16, '"Let us add our own note for the future!"\nsmiled Sora as the lantern glowed.', "Sora and Jun place a new drawing inside the tin."),
    ]
    pages = [
        {
            "pdf_page_index": 1, "printed_page_number": None, "page_role": "cover",
            "layout_template_id": "COVER_STANDARD",
            "illustration_prompt": "Full-bleed cozy attic illustration: Sora and Jun discovering a stained-glass brass lantern and a garden map.",
            "illustration_asset_path": None,
            "slots": {
                "series_brand": "Dugongbooks Readers",
                "stage_badge": "Stage 4",
                "book_title": "The Lantern in the Attic",
                "author_credit": "Series created by Hana Park and Dugongbooks Studio",
            },
        },
        {
            "pdf_page_index": 2, "printed_page_number": None, "page_role": "reading_guide",
            "layout_template_id": "READING_GUIDE_STANDARD",
            "illustration_prompt": None, "illustration_asset_path": None,
            "slots": {
                "guide_title": "Written by Hana Park\nIllustrated by Dugongbooks Studio",
                "before_reading": "BEFORE READING\nTalk together\n• Read the title and ask: What treasures might people keep in an attic?\n• Explain what a 'time capsule' is.",
                "about_the_words": "About the words in this book\n• Story words:\n  attic   lantern   brass   maple   capsule\n• Focus grammar:\n  past tense verbs, quotation marks",
                "during_reading": "DURING READING\nEnjoy the story together:\n• Use expressive voices for dialogue.\n• Pause on page 8 and predict who drew the map.\n• Notice time words like 'just then'.",
            },
        },
    ]
    for story_num, caption, prompt in story_pages:
        pages.append({
            "pdf_page_index": story_num + 2, "printed_page_number": story_num,
            "page_role": "story_page", "layout_template_id": "STORY_PAGE_MID",
            "illustration_prompt": prompt, "illustration_asset_path": None,
            "slots": {"story_caption": caption},
        })
    pages.append({
        "pdf_page_index": 19, "printed_page_number": None, "page_role": "after_reading",
        "layout_template_id": "AFTER_READING_STANDARD",
        "illustration_prompt": None, "illustration_asset_path": None,
        "slots": {
            "comprehension_questions": "AFTER READING\n• Why did Sora and Jun go up to the attic? (Pages 1–2.)\n• What clue was hidden inside the brass lantern? (Pages 6–8.)\n• What did they decide to leave for the future? (Page 16.)",
            "copyright_notice": "Text © Hana Park 2026\nIllustrations © Dugongbooks Studio 2026\nIndependent Blueprint Pilot Edition\n\nAll rights reserved. Created strictly from verified structural specifications.",
            "followup_activity": "TEACHERS & PARENTS:\nDraw a map of your room or park and mark a secret spot for your own time capsule.",
        },
    })
    pages.append({
        "pdf_page_index": 20, "printed_page_number": None, "page_role": "end_matter",
        "layout_template_id": "END_MATTER_STANDARD",
        "illustration_prompt": None, "illustration_asset_path": None,
        "slots": {
            "series_brand": "Dugongbooks Readers",
            "stage_badge": "Stage 4",
            "book_band": "Book Band 4 Blue",
            "book_title": "The Lantern in the Attic",
            "book_summary": "A rainy afternoon turns into a garden treasure hunt.",
            "vocabulary_list": "Dugongbooks Stage 4\nStorybooks\n\nThe Lantern in the Attic\nBridge Over Willow Creek\nThe Clockmaker's Cat\nStorm at Cedar Camp",
            "publisher_mark": "DUGONGBOOKS PRESS\nIndependent Format Reproduction Pilot · Stage 4 (472.8 × 543.6 pt)",
        },
    })
    return {
        "schema_version": "2.0", "creation_mode": "new_original_creation",
        "book_id": "NEW_S4_PILOT_001_THE_LANTERN_IN_THE_ATTIC",
        "target_stage_id": "STAGE_4", "reference_template_profile": "STAGE_4_20P_CALIBRATED",
        "title": "The Lantern in the Attic", "subtitle": None,
        "brand_series_name": "Dugongbooks Readers", "author": "Hana Park", "illustrator": "Dugongbooks Studio",
        "learning_objectives": ["Expressive dialogue reading", "Cause-and-effect sequence", "Text-evidence comprehension"],
        "page_count": 20, "geometry": {"width_pt": 472.8, "height_pt": 543.6},
        "characters": [
            {"name": "Sora", "appearance": "8-year-old girl in red cardigan", "role": "protagonist", "signature_props": ["brass lantern"]},
            {"name": "Jun", "appearance": "7-year-old boy in overalls", "role": "brother", "signature_props": ["yellow flashlight"]},
            {"name": "Aunt Mei", "appearance": "Warm aunt in olive sweater", "role": "mentor", "signature_props": ["garden map"]},
        ],
        "pages": pages,
    }


def build_stage6_pilot():
    story_pages = [
        (1, "Every Saturday morning, Nora and her cousin Owen walked down the steep stone path to Tide Cove. The low tide always uncovered shiny shells, smooth sea glass, and tiny crabs hiding beneath wet pebbles.", "Inset harbor watercolor: Nora and Owen walking down a coastal stone path toward Tide Cove."),
        (2, "That morning, a cool mist hung over the harbor. Near the old wooden pier, Owen noticed a small brass ring half-buried in the damp sand. He knelt down and brushed away the shells carefully.", "Inset beach scene: Owen kneeling beside a wooden pier, uncovering a brass ring in wet sand."),
        (3, '"Look at this!" called Owen. Attached to the ring was a heavy pocket compass with a cracked glass face. Even though it was salt-stained, the needle still spun smoothly and pointed north.', "Inset close-up: Nora and Owen examining an old brass pocket compass."),
        (4, "On the back of the compass case, someone had engraved three neat initials and a tiny lighthouse. Nora looked across the bay toward Harbor Point, where the old white lighthouse stood silent.", "Inset bay view: The back of the compass held up with the distant lighthouse in view."),
        (5, "They walked up to Captain Cho's boat shed to ask if anyone had lost a compass. Captain Cho adjusted his glasses, turned the compass over in his weathered hands, and smiled warmly.", "Inset boathouse: Captain Cho smiling as he inspects the engraved brass compass."),
        (6, '"This belonged to my grandfather sixty years ago," said Captain Cho. "He dropped it during a winter gale." To thank them, he let Nora and Owen ring the brass harbor bell as the mist cleared.', "Inset harbor deck: Nora and Owen ringing the gleaming harbor bell in bright morning sun."),
    ]
    pages = [
        {
            "pdf_page_index": 1, "printed_page_number": None, "page_role": "cover",
            "layout_template_id": "COVER_STANDARD",
            "illustration_prompt": "Full-bleed coastal harbor cover: Nora and Owen holding a brass compass with a white lighthouse across the misty bay.",
            "illustration_asset_path": None,
            "slots": {
                "series_brand": "Dugongbooks Readers",
                "stage_badge": "Stage 6",
                "book_title": "The Compass of Tide Cove",
                "author_credit": "Series created by Hana Park and Dugongbooks Studio",
            },
        },
        {
            "pdf_page_index": 2, "printed_page_number": None, "page_role": "reading_guide",
            "layout_template_id": "READING_GUIDE_STANDARD",
            "illustration_prompt": None, "illustration_asset_path": None,
            "slots": {
                "guide_title": "Written by Hana Park\nIllustrated by Dugongbooks Studio",
                "before_reading": "BEFORE READING\nTalk together\n• Look at the cover and ask: How does a compass help sailors navigate?\n• Discuss what clues an old object might reveal about its owner.",
                "about_the_words": "About the words in this book\n• Rich vocabulary:\n  harbor   compass   engraved   lighthouse   weathered   gale\n• Literary format:\n  Book Serif typography with paragraph indents",
                "during_reading": "DURING READING\nEncourage independent reading:\n• Notice how multi-sentence paragraphs build setting and suspense.\n• Pause on page 4 and infer who might own the compass.",
            },
        },
    ]
    for story_num, caption, prompt in story_pages:
        pages.append({
            "pdf_page_index": story_num + 2, "printed_page_number": story_num,
            "page_role": "story_page", "layout_template_id": "STORY_PAGE_UPPER",
            "illustration_prompt": prompt, "illustration_asset_path": None,
            "slots": {"story_caption": caption},
        })
    pages.append({
        "pdf_page_index": 9, "printed_page_number": None, "page_role": "after_reading",
        "layout_template_id": "AFTER_READING_STANDARD",
        "illustration_prompt": None, "illustration_asset_path": None,
        "slots": {
            "comprehension_questions": "AFTER READING\n• What clue on the compass helped Nora think of Harbor Point? (Page 4.)\n• How had the compass been lost sixty years earlier? (Page 6.)\n• Why do you think Captain Cho felt so grateful?",
            "copyright_notice": "Text © Hana Park 2026\nIllustrations © Dugongbooks Studio 2026\nIndependent Blueprint Pilot Edition (Upper-Stage Format Demo)\n\nAll rights reserved.",
            "followup_activity": "TEACHERS & PARENTS:\nWrite a short paragraph from Captain Cho's grandfather's diary about the winter gale.",
        },
    })
    pages.append({
        "pdf_page_index": 10, "printed_page_number": None, "page_role": "end_matter",
        "layout_template_id": "END_MATTER_STANDARD",
        "illustration_prompt": None, "illustration_asset_path": None,
        "slots": {
            "series_brand": "Dugongbooks Readers",
            "stage_badge": "Stage 6",
            "book_band": "Book Band 6 Orange",
            "book_title": "The Compass of Tide Cove",
            "book_summary": "A salt-stained brass compass leads Nora and Owen to a sixty-year-old harbor mystery.",
            "vocabulary_list": "Dugongbooks Stage 6\nUpper Readers\n\nThe Compass of Tide Cove\nSignals from the Ridge\nThe Clocktower Map\nLanterns on the River",
            "publisher_mark": "DUGONGBOOKS PRESS\nIndependent Format Reproduction Pilot · Stage 6–8 Format (464.4 × 611.5 pt)",
        },
    })
    return {
        "schema_version": "2.0", "creation_mode": "new_original_creation",
        "book_id": "NEW_S6_PILOT_001_THE_COMPASS_OF_TIDE_COVE",
        "target_stage_id": "STAGE_6", "reference_template_profile": "STAGE_6_UPPER_SERIF_CALIBRATED",
        "title": "The Compass of Tide Cove", "subtitle": None,
        "brand_series_name": "Dugongbooks Readers", "author": "Hana Park", "illustrator": "Dugongbooks Studio",
        "learning_objectives": ["Multi-sentence literary paragraphs", "Inference from descriptive clues", "Upper-stage serif reading fluency"],
        "page_count": 10, "geometry": {"width_pt": 464.4, "height_pt": 611.5},
        "characters": [
            {"name": "Nora", "appearance": "10-year-old girl in navy windbreaker", "role": "protagonist", "signature_props": ["notebook"]},
            {"name": "Owen", "appearance": "9-year-old boy in striped sweater", "role": "cousin", "signature_props": ["brass compass"]},
            {"name": "Captain Cho", "appearance": "Kind retired sailor with glasses", "role": "elder", "signature_props": ["harbor bell"]},
        ],
        "pages": pages,
    }


def main():
    out_dir = PROJECT_DIR / "exports/new_books"
    out_dir.mkdir(parents=True, exist_ok=True)
    for builder in (build_stage1p_pilot, build_stage4_pilot, build_stage6_pilot):
        book = builder()
        json_path = out_dir / f"{book['book_id']}.json"
        json_path.write_text(json.dumps(book, indent=2, ensure_ascii=False), encoding="utf-8")
        res = render_book(json_path)
        print("RENDERED:", json.dumps(res))


if __name__ == "__main__":
    main()
