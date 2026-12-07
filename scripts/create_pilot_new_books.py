"""
PHASE 8: Create & Render Pilot New Original Storybooks (Stage 1+ & Stage 4)
Completely original stories, characters, brand ('Sunbeam Readers'), and learning guides,
adhering strictly to the verified ORT structural specs & fixed slot templates.
"""

import json
import sys
from pathlib import Path

PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")
sys.path.insert(0, str(PROJECT_DIR / "renderer"))
from pdf_renderer import render_book  # noqa: E402


def build_stage1p_pilot():
    story_pages = [
        (1, "Mina has a red kite.", "Sunny park lawn. Mina (6-year-old girl in yellow jacket) holds a bright red diamond kite."),
        (2, "Leo has a blue ball.", "Leo (5-year-old boy in green cap) bounces a shiny blue rubber ball beside Mina."),
        (3, "Look! The wind is up.", "Tree leaves flutter sideways. Mina points excitedly at the breezy sky."),
        (4, "Run, Mina, run!", "Mina sprints across the grass holding the kite string as the kite lifts off."),
        (5, "Up, up, up goes the kite!", "The red kite climbs high above the park trees; Leo cheers and waves."),
        (6, "Oh no! It is in the tree!", "The red kite tail catches on a low oak branch. Mina and Leo look up worriedly."),
        (7, "Dad can help.", "Mina's dad arrives smiling with a long wooden pole and gently frees the kite."),
        (8, "The red kite can fly again!", "Mina, Leo, and Dad watch the red kite soar happily in the clear sky."),
    ]

    pages = [
        {
            "pdf_page_index": 1,
            "printed_page_number": None,
            "page_role": "cover",
            "layout_template_id": "COVER_STANDARD",
            "illustration_prompt": "Front cover illustration: Mina and Leo laughing on a sunny green hill while a bright red diamond kite flies above them. Warm storybook watercolor style.",
            "illustration_asset_path": None,
            "slots": {
                "series_brand": "Sunbeam Readers",
                "stage_badge": "Stage 1+",
                "book_title": "Mina and the Red Kite",
                "author_credit": "Written by Hana Park  |  Illustrated by Studio Sunbeam",
            },
        },
        {
            "pdf_page_index": 2,
            "printed_page_number": None,
            "page_role": "reading_guide",
            "layout_template_id": "READING_GUIDE_STANDARD",
            "illustration_prompt": None,
            "illustration_asset_path": None,
            "slots": {
                "guide_title": "Reading Guide · Stage 1+ (12-Page Pattern)",
                "before_reading": "BEFORE READING\n• Look at the cover together and point to the red kite.\n• Ask: Have you ever flown a kite on a windy day?\n• Introduce the characters: Mina, Leo, and Dad.",
                "during_reading": "DURING READING\n• Encourage the child to point under each word as they read.\n• Notice repeated words like 'red', 'kite', 'up', and 'run'.\n• Pause on page 6 and ask: How can Mina get the kite down?",
                "about_the_words": "ABOUT THE WORDS IN THIS BOOK\n• High-frequency words: the, a, is, in, it, has, can, look\n• Topic & phonics words: red, kite, wind, run, tree, fly, help",
            },
        },
    ]

    for story_num, caption, prompt in story_pages:
        pages.append({
            "pdf_page_index": story_num + 2,
            "printed_page_number": story_num,
            "page_role": "story_page",
            "layout_template_id": "STORY_PAGE_EARLY",
            "illustration_prompt": prompt,
            "illustration_asset_path": None,
            "slots": {
                "story_caption": caption,
            },
        })

    pages.append({
        "pdf_page_index": 11,
        "printed_page_number": None,
        "page_role": "after_reading",
        "layout_template_id": "AFTER_READING_STANDARD",
        "illustration_prompt": None,
        "illustration_asset_path": None,
        "slots": {
            "after_reading_title": "After Reading",
            "comprehension_questions": "TALK ABOUT THE STORY\n1. What color is Mina's kite? (Look back at page 1.)\n2. What happened when the wind blew the kite high? (Page 6.)\n3. Who helped Mina get the kite out of the tree? (Page 7.)\n4. How did Mina feel at the end of the story?",
            "followup_activity": "FOLLOW-UP ACTIVITY\nDraw your own kite and write two words to describe it (for example: 'big blue kite').",
            "copyright_notice": "Sunbeam Readers Original Pilot Edition (2026). Created independently using ORT Series Blueprint v2.0 structural specifications. Original text and characters.",
        },
    })

    pages.append({
        "pdf_page_index": 12,
        "printed_page_number": None,
        "page_role": "end_matter",
        "layout_template_id": "END_MATTER_STANDARD",
        "illustration_prompt": None,
        "illustration_asset_path": None,
        "slots": {
            "series_brand": "Sunbeam Readers",
            "stage_badge": "Stage 1+",
            "book_title": "Mina and the Red Kite",
            "book_summary": "It is a windy day in the park! Mina wants to fly her bright red kite, but the breeze carries it into a tall oak tree. Can Dad help save the day?",
            "vocabulary_list": "KEY WORDS: red, kite, blue, ball, wind, run, up, tree, help, fly",
            "publisher_mark": "Sunbeam Learning Press · Independent Blueprint Pilot · Stage 1+ (475.7 x 543.6 pt)",
        },
    })

    return {
        "schema_version": "2.0",
        "creation_mode": "new_original_creation",
        "book_id": "NEW_S1P_PILOT_001_MINA_AND_THE_RED_KITE",
        "target_stage_id": "STAGE_1_PLUS",
        "reference_template_profile": "STAGE_1_PLUS_12P_STANDARD",
        "title": "Mina and the Red Kite",
        "subtitle": None,
        "brand_series_name": "Sunbeam Readers",
        "author": "Hana Park",
        "illustrator": "Studio Sunbeam",
        "learning_objectives": [
            "Recognize repeated high-frequency sight words in short sentences.",
            "Connect visual scene cues with simple action verbs.",
            "Recall beginning, problem, and resolution in an 8-page story.",
        ],
        "page_count": 12,
        "geometry": {"width_pt": 475.7, "height_pt": 543.6},
        "characters": [
            {"name": "Mina", "appearance": "6-year-old girl with twin braids and a bright yellow raincoat", "role": "protagonist", "signature_props": ["red diamond kite"]},
            {"name": "Leo", "appearance": "5-year-old boy wearing a green cap and striped shirt", "role": "friend", "signature_props": ["blue rubber ball"]},
            {"name": "Dad", "appearance": "Tall friendly father in a navy sweater and glasses", "role": "helper", "signature_props": ["wooden pole"]},
        ],
        "pages": pages,
    }


def build_stage4_pilot():
    story_pages = [
        (1, "Rain tapped loudly on the window. Sora and Jun had to stay inside all afternoon.", "Rainy afternoon living room. Sora (8) and Jun (7) look out at the rain."),
        (2, '"Let us tidy the attic," said Aunt Mei. "You might find an old board game."', "Aunt Mei points toward the wooden attic stairs with a warm smile."),
        (3, "Sora climbed the creaking stairs first. Jun followed close behind with a flashlight.", "Narrow wooden stairs leading up to a cozy, sunlit-through-skylight attic."),
        (4, "The attic was full of neat cardboard boxes, old coats, and stacked picture frames.", "Wide view of the attic filled with labeled storage boxes and dusty trunks."),
        (5, '"Look behind that blue trunk!" whispered Jun. Something brass was shining in the corner.', "Jun shines his flashlight on a glint of brass behind a blue vintage trunk."),
        (6, "Sora carefully pulled out a small brass lantern with colored glass panels.", "Sora lifts a charming antique brass lantern with red, blue, and amber glass."),
        (7, '"What is inside it?" asked Jun. A folded piece of paper was tucked under the lid.', "Close-up of the lantern lid open, revealing a neatly folded cream note."),
        (8, "Sora opened the note. It was a hand-drawn map of their own garden!", "Sora and Jun study a hand-drawn garden map showing a pond, bench, and maple tree."),
        (9, '"Look at the star under the big maple tree," said Sora. "Who drew this?"', "Sora points to a drawn star beside a maple tree on the map."),
        (10, "They hurried downstairs to show Aunt Mei. She laughed as soon as she saw the paper.", "Kitchen table. Aunt Mei smiles with recognition as she holds the map."),
        (11, '"I made that map when I was your age!" said Aunt Mei. "I hid a time capsule."', "Aunt Mei tells the story while Sora and Jun lean in eagerly."),
        (12, "Just then, the rain stopped and a bright rainbow appeared over the backyard.", "Through the back door, sunlight streams onto the wet green garden and a rainbow."),
        (13, "Sora, Jun, and Aunt Mei put on their boots and walked straight to the maple tree.", "All three walk across the damp lawn in rain boots toward a large maple tree."),
        (14, "Jun spotted a flat stepping stone right where the star was marked on the map.", "Jun kneels beside a moss-edged stepping stone under the maple roots."),
        (15, "Under the stone sat a sealed tin box holding glass marbles and a tiny wooden boat.", "Open tin box revealing shiny marbles, a miniature wooden boat, and a faded photo."),
        (16, '"Now let us add our own note for the future!" smiled Sora as the lantern glowed.', "Sora and Jun place a new drawing inside the tin while the brass lantern shines nearby."),
    ]

    pages = [
        {
            "pdf_page_index": 1,
            "printed_page_number": None,
            "page_role": "cover",
            "layout_template_id": "COVER_STANDARD",
            "illustration_prompt": "Cover illustration: Sora and Jun in a warm cozy attic holding a glowing brass lantern with stained-glass panels and a hand-drawn garden map.",
            "illustration_asset_path": None,
            "slots": {
                "series_brand": "Sunbeam Readers",
                "stage_badge": "Stage 4",
                "book_title": "The Lantern in the Attic",
                "author_credit": "Written by Hana Park  |  Illustrated by Studio Sunbeam",
            },
        },
        {
            "pdf_page_index": 2,
            "printed_page_number": None,
            "page_role": "reading_guide",
            "layout_template_id": "READING_GUIDE_STANDARD",
            "illustration_prompt": None,
            "illustration_asset_path": None,
            "slots": {
                "guide_title": "Reading Guide · Stage 4 (20-Page Pattern)",
                "before_reading": "BEFORE READING\n• Read the title and ask: What kinds of treasures might people keep in an attic?\n• Explain what a 'time capsule' is and ask what the child would put inside one.",
                "during_reading": "DURING READING\n• Practice using expressive voices for quotation-marked dialogue.\n• Pause on page 8 and ask: Why do you think the map shows their own garden?\n• Notice sequence words like 'first', 'just then', and 'now'.",
                "about_the_words": "ABOUT THE WORDS IN THIS BOOK\n• Story vocabulary: attic, brass, lantern, capsule, maple, rainbow, stepping stone\n• Focus grammar: past tense verbs, dialogue punctuation, compound sentences",
            },
        },
    ]

    for story_num, caption, prompt in story_pages:
        pages.append({
            "pdf_page_index": story_num + 2,
            "printed_page_number": story_num,
            "page_role": "story_page",
            "layout_template_id": "STORY_PAGE_MID",
            "illustration_prompt": prompt,
            "illustration_asset_path": None,
            "slots": {
                "story_caption": caption,
            },
        })

    pages.append({
        "pdf_page_index": 19,
        "printed_page_number": None,
        "page_role": "after_reading",
        "layout_template_id": "AFTER_READING_STANDARD",
        "illustration_prompt": None,
        "illustration_asset_path": None,
        "slots": {
            "after_reading_title": "After Reading",
            "comprehension_questions": "TALK ABOUT THE STORY\n1. Why did Sora and Jun go up to the attic? (Pages 1-2.)\n2. What clue was hidden inside the brass lantern? (Pages 6-8.)\n3. Why did Aunt Mei laugh when she saw the map? (Pages 10-11.)\n4. What did Sora and Jun decide to do at the end? (Page 16.)",
            "followup_activity": "FOLLOW-UP ACTIVITY\nDraw a map of your room or park and mark a secret spot with a star. Write three items you would save in a time capsule.",
            "copyright_notice": "Sunbeam Readers Original Pilot Edition (2026). Created independently using ORT Series Blueprint v2.0 structural specifications. Original text and characters.",
        },
    })

    pages.append({
        "pdf_page_index": 20,
        "printed_page_number": None,
        "page_role": "end_matter",
        "layout_template_id": "END_MATTER_STANDARD",
        "illustration_prompt": None,
        "illustration_asset_path": None,
        "slots": {
            "series_brand": "Sunbeam Readers",
            "stage_badge": "Stage 4",
            "book_title": "The Lantern in the Attic",
            "book_summary": "A rainy afternoon turns into a treasure hunt when Sora and Jun discover a brass lantern and a mysterious garden map hidden in Aunt Mei's attic.",
            "vocabulary_list": "KEY WORDS: attic, flashlight, brass, lantern, folded, map, capsule, rainbow, marbles",
            "publisher_mark": "Sunbeam Learning Press · Independent Blueprint Pilot · Stage 4 (472.8 x 543.6 pt)",
        },
    })

    return {
        "schema_version": "2.0",
        "creation_mode": "new_original_creation",
        "book_id": "NEW_S4_PILOT_001_THE_LANTERN_IN_THE_ATTIC",
        "target_stage_id": "STAGE_4",
        "reference_template_profile": "STAGE_4_20P_STANDARD",
        "title": "The Lantern in the Attic",
        "subtitle": None,
        "brand_series_name": "Sunbeam Readers",
        "author": "Hana Park",
        "illustrator": "Studio Sunbeam",
        "learning_objectives": [
            "Read dialogue fluently using quotation marks and speaker tags.",
            "Follow a multi-step cause-and-effect mystery narrative.",
            "Use story evidence to answer comprehension questions.",
        ],
        "page_count": 20,
        "geometry": {"width_pt": 472.8, "height_pt": 543.6},
        "characters": [
            {"name": "Sora", "appearance": "8-year-old girl with short dark hair and a red cardigan", "role": "protagonist", "signature_props": ["brass lantern"]},
            {"name": "Jun", "appearance": "7-year-old boy in overalls and yellow sneakers", "role": "brother", "signature_props": ["yellow flashlight"]},
            {"name": "Aunt Mei", "appearance": "Warm aunt in an olive sweater with curly hair", "role": "mentor", "signature_props": ["garden map"]},
        ],
        "pages": pages,
    }


def main():
    out_dir = PROJECT_DIR / "exports/new_books"
    out_dir.mkdir(parents=True, exist_ok=True)

    for builder in (build_stage1p_pilot, build_stage4_pilot):
        book = builder()
        json_path = out_dir / f"{book['book_id']}.json"
        json_path.write_text(json.dumps(book, indent=2, ensure_ascii=False), encoding="utf-8")
        res = render_book(json_path)
        print("RENDERED:", json.dumps(res))


if __name__ == "__main__":
    main()
