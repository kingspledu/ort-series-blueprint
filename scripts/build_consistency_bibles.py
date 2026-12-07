"""
Builds the complete 251-book Character & Background Consistency Source for ORT Stage 1+-8:
  - Preserves all 10 existing characters and 5 existing backgrounds from ort-lf-g1-characters
  - Adds 14 new photorealistic 35mm Kodak characters (total 24) + 2 new height lineup prompts
  - Adds 19 new photorealistic 35mm 2x2 (+14% right watermark margin) 4-view backgrounds (total 24)
  - Maps ALL 251 storybooks from manifest/source_manifest.json to exact character_ids and background_ids
Outputs:
  - consistency/all_251_books_entity_matrix.json
  - consistency/all_251_books_entity_matrix.csv
  - consistency/characters_expanded.json
  - consistency/backgrounds_expanded.json
"""

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")
CONSISTENCY_DIR = PROJECT_DIR / "consistency"
MANIFEST_PATH = PROJECT_DIR / "manifest/source_manifest.json"
BASE_CHARS_PATH = CONSISTENCY_DIR / "base_ort_lf_g1_characters.json"

STYLE_CORE = (
    "Photorealistic 35mm Kodak film photography, natural authentic skin texture, real fabric weaves, "
    "lifelike hair strands, crisp studio portrait lens (50mm f/4). Strictly live-action real-life "
    "photograph ONLY (NO illustration, NO cartoon, NO watercolor, NO anime, NO 3D CGI render, NO plastic skin)."
)


def make_turnaround_prompt(name: str, visual: str) -> str:
    return (
        "Photorealistic 35mm Kodak film photography character turnaround reference sheet in a wide horizontal "
        "16:9 editorial layout on a completely plain neutral mid-gray studio backdrop (#C8C8C8) with soft, even, "
        f"shadowless studio lighting. {STYLE_CORE}\n"
        "EXACT PANEL COMPOSITION:\n"
        "- Left (40% width): 1 large, razor-sharp, detailed chest-up front-facing portrait.\n"
        "- Center-left: 1 smaller clean 90-degree side-profile head-and-shoulders bust portrait.\n"
        "- Center-right: 1 full-body front-view standing pose from head to toe with shoes fully visible on the studio floor.\n"
        "- Far right: 1 full-body back-view standing pose from head to toe with shoes fully visible on the studio floor.\n"
        "STRICT CONSISTENCY & CLEANLINESS: Exact same real person, identical face, hairstyle, body proportions, outfit, "
        "and footwear across all 4 views. Plain neutral gray studio background only. STRICTLY NO text, NO names, "
        "NO labels, NO titles, NO numbers, NO expression grids, NO color swatches, NO props display, NO borders, "
        "NO decorative frames, NO logos, NO complex background, NO watermark.\n\n"
        f"CHARACTER: {name}, {visual}"
    )


def make_bg_4view_prompt(era_note: str, views: list) -> str:
    views_block = "\n".join(views)
    return (
        "Photorealistic 35mm Kodak film photography 2x2 four-panel architectural & environment reference sheet "
        "on a 16:9 horizontal canvas. CRITICAL LAYOUT RULE: Place the 2x2 grid of 4 clean borderless panels "
        "(separated by thin crisp pure-white #FFFFFF gutters) strictly within the LEFT 86% of the canvas width ONLY. "
        "Leave the RIGHT 14% of the canvas width as a completely blank, solid pure-white (#FFFFFF) empty margin "
        f"with ZERO artwork inside it (watermark isolation margin). {STYLE_CORE} "
        f"Natural cinematic lighting, {era_note}, ZERO people/characters in frame, STRICTLY NO text, "
        "NO signs with readable letters, NO labels, NO watermark inside the left 86% artwork.\n"
        f"{views_block}"
    )


def make_height_sheet_prompt(chars_list: list) -> str:
    ordered = sorted(chars_list, key=lambda c: c["height_cm"], reverse=True)
    tallest = ordered[0]["height_cm"]
    shortest = ordered[-1]["height_cm"]
    lines = []
    for i, c in enumerate(ordered, 1):
        lines.append(f"{i} ({c['height_cm']}cm): {c['name']} — {c['visual']}")
    return (
        "Photorealistic 35mm Kodak film photography full-body height-comparison lineup chart in a wide horizontal "
        "16:9 composition on a plain neutral mid-gray studio background (#C8C8C8) with very faint subtle horizontal "
        f"light-gray height reference lines across the backdrop (strictly NO numbers, NO text). {STYLE_CORE} "
        f"All {len(ordered)} characters stand side-by-side in a single straight horizontal row on the exact same "
        "flat studio floor line, facing directly forward toward the camera, full-body head to toe completely visible "
        f"with shoes/paws resting on the floor, strictly scaled to accurate relative heights in strict descending order "
        f"from tallest on the far left ({tallest}cm) to shortest on the far right ({shortest}cm). "
        "STRICTLY NO text, NO numbers, NO letters, NO labels, NO watermark.\n\n"
        f"{len(ordered)} characters standing side-by-side from left to right (tallest to shortest):\n"
        + "\n".join(lines)
    )


NEW_CHARACTERS = [
    {
        "id": "dev_patel",
        "name": "Dev Patel",
        "name_ko": "데브 파텔",
        "role": "Tech-Savvy Best Friend · 과학/컴퓨터 단짝 친구",
        "ort_map": "Nadim",
        "group": "friends",
        "groupLabel": "친구 (Friends)",
        "height_cm": 127,
        "summary_ko": "8세 영리한 인도계 미국인 소년 · 짙은 흑발 단정 컷 · 네이비 뿔테 안경 · 머스타드 맨투맨 · 다크 진",
        "visual": "8-year-old clever South Asian-American boy, warm medium-brown skin, neat short straight black hair, friendly bright eyes behind thin dark-navy rectangular eyeglasses, curious smile. Wearing a mustard-yellow cotton crewneck sweatshirt with a small chest pocket, dark indigo straight jeans, and navy-and-white running sneakers.",
        "prompt_token": "Dev Patel (8yo South Asian-American boy, 127cm, short black hair, thin navy rectangular glasses, mustard crewneck sweatshirt, dark indigo jeans, navy sneakers)",
        "evidence": "Stage 5–8 과학·발명·우주·잠수함 모험 에피소드 핵심 동료 (Red Planet, Submarine Adventure, The Rainbow Machine 등)",
    },
    {
        "id": "priya_nair",
        "name": "Priya Nair",
        "name_ko": "프리야 나이르",
        "role": "Creative Classmate · 창의적인 반 친구",
        "ort_map": "Anneena",
        "group": "friends",
        "groupLabel": "친구 (Friends)",
        "height_cm": 123,
        "summary_ko": "8세 밝은 남아시아계 미국인 소녀 · 긴 흑발 단일 브레이드 · 틸(청록) 가디건 + 흰 블라우스 · 데님 스커트",
        "visual": "8-year-old lively South Asian-American girl, warm olive-brown skin, long glossy black hair styled in a single neat side braid with a teal fabric hair tie, bright expressive dark eyes, warm confident smile. Wearing a soft teal cotton cardigan over a white collared t-shirt, knee-length denim skirt, white crew socks, and burgundy canvas sneakers.",
        "prompt_token": "Priya Nair (8yo South Asian-American girl, 123cm, long black side braid with teal tie, teal cardigan over white shirt, denim skirt, burgundy canvas sneakers)",
        "evidence": "Stage 5–8 문화·역사·탐험 에피소드 핵심 동료 (Chinese Adventure, The Willow Pattern Plot, A Day in London 등)",
    },
    {
        "id": "owen_blake",
        "name": "Owen Blake",
        "name_ko": "오웬 블레이크",
        "role": "Older Schoolyard Rival · 상급생 라이벌",
        "ort_map": "Barry / Older Rival",
        "group": "friends",
        "groupLabel": "친구 (Friends)",
        "height_cm": 136,
        "summary_ko": "10세 체격 큰 상급생 소년 · 헝클어진 적갈색 헤어 · 주근깨 · 레드/블랙 래글런 티셔츠 · 카고 팬츠",
        "visual": "10-year-old sturdy fair-skinned American boy, slightly tousled reddish-brown hair, light freckles across nose, mischievous confident smirk, broader build than 7-year-olds. Wearing a red-and-black long-sleeve raglan baseball t-shirt, olive-gray cargo pants, and scuffed black high-top sneakers.",
        "prompt_token": "Owen Blake (10yo sturdy boy, 136cm, tousled reddish-brown hair, freckles, red-and-black raglan baseball shirt, olive cargo pants, black high-top sneakers)",
        "evidence": "학교 운동장·고카트 경주·갈등 해결 에피소드 (The Bully, The Go-kart Race, Tug of War 등)",
    },
    {
        "id": "tessa_brooks",
        "name": "Tessa Brooks",
        "name_ko": "테사 브룩스",
        "role": "Sam's Preschool Buddy · 샘의 유치원 단짝",
        "ort_map": "Lee / Kipper's Friend",
        "group": "friends",
        "groupLabel": "친구 (Friends)",
        "height_cm": 110,
        "summary_ko": "5세 활발한 금발 꼬마 소녀 · 곱슬 포니테일 · 코랄 핑크 스웨트셔츠 · 네이비 레깅스 · 찍찍이 운동화",
        "visual": "5-year-old energetic fair-skinned American girl, curly golden-blonde hair in a bouncy high ponytail with a ribbon, rosy cheeks, wide joyful smile. Wearing a soft coral-pink fleece sweatshirt, navy cotton leggings, and white velcro toddler sneakers.",
        "prompt_token": "Tessa Brooks (5yo fair-skinned girl, 110cm, curly golden-blonde high ponytail, coral-pink sweatshirt, navy leggings, white velcro sneakers)",
        "evidence": "샘(막내) 중심 생일·놀이 에피소드 (Kipper's Birthday, Nobody Wanted to Play, Kipper the Clown 등)",
    },
    {
        "id": "grandpa_arthur",
        "name": "Grandpa Arthur",
        "name_ko": "아서 할아버지",
        "role": "Grandfather · 할아버지",
        "ort_map": "Grandad",
        "group": "family",
        "groupLabel": "가족 (Family)",
        "height_cm": 175,
        "summary_ko": "69세 온화한 할아버지 · 은발 짧은 헤어 · 얇은 은테 안경 · 올리브 트위드 조끼 + 체크 셔츠 · 코듀로이 팬츠",
        "visual": "69-year-old gentle American grandfather, fair weathered skin with warm smile lines, neatly combed thinning silver-gray hair, thin silver wire-frame glasses. Wearing an olive-green knit vest over a light-blue plaid flannel shirt, warm brown corduroy trousers, and sturdy brown leather walking shoes.",
        "prompt_token": "Grandpa Arthur (69yo grandfather, 175cm, silver-gray hair, thin wire glasses, olive knit vest over light-blue plaid shirt, brown corduroy pants, brown leather shoes)",
        "evidence": "가족 행사·회상·할머니 집 에피소드 (The Wedding, The Big Breakfast, What Was It Like 등)",
    },
    {
        "id": "aunt_claire",
        "name": "Aunt Claire",
        "name_ko": "클레어 이모",
        "role": "Aunt & New Mother · 이모",
        "ort_map": "Aunt / Baby-sitter",
        "group": "family",
        "groupLabel": "가족 (Family)",
        "height_cm": 163,
        "summary_ko": "31세 다정한 이모 · 어깨 길이 밝은 갈색 단발 · 라벤더 니트 탑 · 베이지 와이드 팬츠 · 플랫 슈즈",
        "visual": "31-year-old warm American woman, fair natural complexion, soft wavy honey-brown lob haircut, gentle eyes, affectionate smile. Wearing a soft lavender ribbed knit long-sleeve top, warm beige cotton trousers, and cream leather flats.",
        "prompt_token": "Aunt Claire (31yo warm aunt, 163cm, wavy honey-brown lob hair, soft lavender knit top, beige trousers, cream flats)",
        "evidence": "결혼식·아기 탄생·돌봄 에피소드 (The Wedding, The New Baby, The Baby-sitter 등)",
    },
    {
        "id": "baby_lily",
        "name": "Baby Lily",
        "name_ko": "아기 릴리",
        "role": "Baby Cousin · 아기 사촌",
        "ort_map": "The New Baby",
        "group": "family",
        "groupLabel": "가족 (Family)",
        "height_cm": 72,
        "summary_ko": "10개월 아기 · 보송보송한 연갈색 잔머리 · 크림색 니트 우주복 · 부드러운 캔버스 아기 신발",
        "visual": "10-month-old happy fair-skinned baby girl (72cm standing/supported height), wispy light-brown baby hair, chubby cheeks, bright curious eyes, wide toothy baby grin. Wearing a cozy cream-white knit cotton romper with small wooden buttons and soft pale-yellow knitted booties.",
        "prompt_token": "Baby Lily (10-month-old baby girl, 72cm, wispy light-brown hair, chubby cheeks, cream knit cotton romper, pale-yellow booties)",
        "evidence": "새 아기·가족 축하 에피소드 (The New Baby, The Wedding 등)",
    },
    {
        "id": "whiskers_cat",
        "name": "Whiskers",
        "name_ko": "위스커스 (이웃 고양이)",
        "role": "Neighborhood Tabby Cat · 이웃집 고양이",
        "ort_map": "Cat / Catkin",
        "group": "family",
        "groupLabel": "가족/반려동물 (Family & Pets)",
        "height_cm": 26,
        "summary_ko": "체고 26cm 줄무늬 치즈 태비 고양이 · 초록 눈 · 흰 앞발 양말 · 민트색 목줄",
        "visual": "Small nimble ginger-and-white striped tabby cat (26cm tall at shoulder), bright emerald-green eyes, pink nose, white paws and chest bib, long striped tail, wearing a thin mint-green breakaway collar with a tiny silver bell.",
        "prompt_token": "Whiskers (26cm ginger-and-white tabby cat, emerald-green eyes, white paws, thin mint-green collar with tiny silver bell)",
        "evidence": "고양이 등장 에피소드 (Go Away Cat, Catkin the Kitten, A Cat in the Tree 등)",
    },
    {
        "id": "mr_henderson",
        "name": "Mr. Henderson",
        "name_ko": "헨더슨 선생님/아빠",
        "role": "School Coach & Neighbor Dad · 체육 교사/이웃 아빠",
        "ort_map": "Wilf's Dad / Coach / Mr Johnson",
        "group": "school",
        "groupLabel": "학교/지역사회 (School & Community)",
        "height_cm": 177,
        "summary_ko": "41세 듬직한 흑인 미국인 체육교사/이웃 아빠 · 짧은 수염 · 포레스트 그린 피케 셔츠 · 네이비 트랙팬츠 · 호루라기",
        "visual": "41-year-old warm athletic Black American man (Noah's father and school sports coach), rich brown skin, short buzz cut, neatly trimmed short beard, encouraging grin. Wearing a forest-green cotton polo shirt with a silver whistle on a lanyard, dark-navy athletic chino pants, and gray running shoes.",
        "prompt_token": "Mr. Henderson (41yo Black American coach & neighbor father, 177cm, buzz cut, neat short beard, forest-green polo shirt, whistle lanyard, navy pants, gray sneakers)",
        "evidence": "학교 체육·연극·이웃 협력 에피소드 (Goal, The Play, Tug of War, Olympic Adventure 등)",
    },
    {
        "id": "mrs_chen",
        "name": "Mrs. Chen",
        "name_ko": "첸 여사 (서점·상점 주인/사서)",
        "role": "Shopkeeper & Librarian · 지역 상점 주인/사서",
        "ort_map": "Shopkeeper / Librarian",
        "group": "community",
        "groupLabel": "학교/지역사회 (School & Community)",
        "height_cm": 161,
        "summary_ko": "45세 상냥한 동아시아계 여성 · 깔끔한 번 헤어 · 린넨 앞치마 + 스트라이프 셔츠 · 다크 팬츠",
        "visual": "45-year-old friendly East Asian-American woman, warm light complexion, dark brown hair tied in a neat low bun, gentle observant smile. Wearing a soft oatmeal-linen shop apron over a navy-and-white fine-striped cotton blouse, dark charcoal trousers, and comfortable black leather loafers.",
        "prompt_token": "Mrs. Chen (45yo East Asian-American shopkeeper/librarian, 161cm, neat low bun, oatmeal linen apron over striped blouse, charcoal pants, black loafers)",
        "evidence": "상점·펫샵·도서관·박물관 안내 에피소드 (The Pet Shop, Shopping, Book Week, A Day in London 등)",
    },
    {
        "id": "officer_garcia",
        "name": "Ranger Garcia",
        "name_ko": "가르시아 구조대원/레인저",
        "role": "Park Ranger & Rescue Helper · 공원 관리원/구조대원",
        "ort_map": "Firefighter / Rescuer / Ranger",
        "group": "community",
        "groupLabel": "학교/지역사회 (School & Community)",
        "height_cm": 178,
        "summary_ko": "35세 믿음직한 히스패닉계 미국인 레인저/구조대원 · 짧은 다크 헤어 · 카키 유틸리티 셔츠 · 다크 카고 팬츠 · 워커 부츠",
        "visual": "35-year-old dependable Hispanic-American park ranger and community rescuer, warm tan skin, short neatly styled dark brown hair, calm reassuring smile. Wearing a crisp khaki utility button-up field shirt with rolled sleeves, dark olive cargo trousers, leather utility belt, and sturdy brown hiking boots.",
        "prompt_token": "Ranger Garcia (35yo Hispanic-American ranger/rescuer, 178cm, short dark hair, khaki utility field shirt, dark olive cargo pants, brown hiking boots)",
        "evidence": "구조·화재·홍수·야외 안전 에피소드 (Fire, Helicopter Rescue, Bush Fire, Flood, Ship in Trouble 등)",
    },
    {
        "id": "captain_vance",
        "name": "Captain Vance",
        "name_ko": "밴스 선장 (모험 항해사)",
        "role": "Adventure Sea Captain · 모험 선장/탐험가",
        "ort_map": "Captain / Pirate / Explorer",
        "group": "adventure",
        "groupLabel": "모험/역사 (Stage 5–8 Adventure)",
        "height_cm": 181,
        "summary_ko": "48세 호탕한 선장/탐험가 · 소금기 서린 갈색 턱수염 · 짙은 네이비 피코트/선원 니트 · 가죽 부츠",
        "visual": "48-year-old charismatic weathered sea captain and explorer, sun-tanned skin, windblown salt-and-pepper brown hair and neatly trimmed full beard, jovial twinkling eyes. Wearing a heavy navy-blue wool fisherman's sweater under a worn dark-canvas maritime jacket, rugged dark trousers, and weathered brown leather sea boots.",
        "prompt_token": "Captain Vance (48yo weathered sea captain, 181cm, salt-and-pepper beard, navy wool fisherman sweater under dark canvas maritime jacket, weathered leather boots)",
        "evidence": "Stage 5–8 항해·해적·섬·바이킹 모험 에피소드 (Pirate Adventure, Crab Island, The Treasure Chest, Viking Adventure, A Sea Mystery 등)",
    },
    {
        "id": "professor_aldridge",
        "name": "Professor Aldridge",
        "name_ko": "올드리지 교수 (발명가/역사학자)",
        "role": "Inventor & Historian · 발명가/박물관 학자",
        "ort_map": "Professor / Inventor / Historian",
        "group": "adventure",
        "groupLabel": "모험/역사 (Stage 5–8 Adventure)",
        "height_cm": 174,
        "summary_ko": "58세 괴짜 발명가/역사학자 · 헝클어진 흰머리 · 둥근 뿔테 안경 · 브라운 트위드 재킷 + 보타이 · 포켓 노트",
        "visual": "58-year-old eccentric warm-hearted inventor and museum historian, wild tufts of curly white-gray hair, round tortoiseshell glasses perched on nose, delighted expression. Wearing a herringbone brown tweed blazer with elbow patches over a pale-blue shirt and burgundy bow tie, gray wool trousers, and brown brogue shoes.",
        "prompt_token": "Professor Aldridge (58yo eccentric inventor/historian, 174cm, wild white-gray hair, round tortoiseshell glasses, brown tweed blazer, burgundy bow tie, brogues)",
        "evidence": "Stage 5–8 발명·우주·고대 역사 에피소드 (Vanishing Cream, The Rainbow Machine, Victorian Adventure, Egyptian Adventure, Roman Adventure 등)",
    },
    {
        "id": "lady_eleanor",
        "name": "Lady Eleanor",
        "name_ko": "엘리너 공주/귀족",
        "role": "Historical Royal & Folktale Guide · 역사·동화 왕족",
        "ort_map": "Princess / Queen / Historical Noble",
        "group": "adventure",
        "groupLabel": "모험/역사 (Stage 5–8 Adventure)",
        "height_cm": 166,
        "summary_ko": "26세 기품 있고 유쾌한 역사 시대 귀족/공주 · 긴 웨이브 갈색 머리 · 에메랄드 벨벳 중세풍 드레스 · 가죽 부츠",
        "visual": "26-year-old spirited historical noblewoman, fair warm skin, long wavy auburn-brown hair half-pinned back with a simple brass circlet, warm adventurous smile. Wearing a tailored deep-emerald velvet medieval-inspired gown with cream linen undersleeves and a simple brown leather belt, practical soft leather boots.",
        "prompt_token": "Lady Eleanor (26yo spirited historical noblewoman, 166cm, long wavy auburn hair, simple brass circlet, deep-emerald velvet medieval gown with cream sleeves)",
        "evidence": "Stage 5–8 성·왕관·전설 에피소드 (Castle Adventure, The Laughing Princess, The Stolen Crown 1-2, Robin Hood, Sleeping Beauty 등)",
    },
]


NEW_BACKGROUNDS = [
    {
        "id": "new_house_attic_secret_room",
        "name": "New House, Moving Day & Secret Attic",
        "name_ko": "새집 · 이사 날과 다락 비밀방",
        "tier": "Tier 1: Home Expansion",
        "location_token": "Spacious sunlit 2020s American brick-and-wood suburban house with moving boxes, hallway staircase, and cozy wooden attic secret room with skylight and vintage doll house",
        "era_note": "contemporary 2020s American suburban family home interior and attic",
        "views": [
            "Panel 1 (Top-Left): Wide exterior view of a charming two-story suburban family house on moving day with open front door and cardboard boxes neatly stacked on the porch.",
            "Panel 2 (Top-Right): Eye-level interior hallway with wooden staircase, floral wallpaper being refreshed, and bright natural light from upstairs.",
            "Panel 3 (Bottom-Left): Cozy wooden-floored secret attic room with angled ceiling beams, vintage wooden trunks, and a handcrafted miniature wooden dollhouse near the window.",
            "Panel 4 (Bottom-Right): Warm late-afternoon golden sunlight streaming through the attic skylight onto dusty wood floorboards and an old brass lantern.",
        ],
    },
    {
        "id": "kids_bedroom_magic_portal",
        "name": "Kids' Bedroom & Magic Key Desk",
        "name_ko": "아이들 침실과 마법 열쇠 책상",
        "tier": "Tier 1: Home Expansion",
        "location_token": "Cozy sunlit children's bedroom with twin wooden beds, painted bookshelf, miniature wooden dollhouse on a low table, and a warm brass antique key resting in a small carved box",
        "era_note": "contemporary 2020s cozy children's bedroom with subtle magical golden glow",
        "views": [
            "Panel 1 (Top-Left): Wide shot of a warm children's bedroom with two wooden beds, colorful quilts, window overlooking oak trees, and a miniature wooden house on a table.",
            "Panel 2 (Top-Right): Eye-level view from child height looking toward a wooden desk with storybooks, crayons, and a small carved wooden box.",
            "Panel 3 (Bottom-Left): Close-up detail of an antique ornate brass key resting on a folded linen cloth beside a miniature wooden house.",
            "Panel 4 (Bottom-Right): Evening twilight mood in the bedroom with bedside lamp off and a soft warm golden light emanating gently from the brass key on the wooden desk.",
        ],
    },
    {
        "id": "grandma_cottage_garden",
        "name": "Grandma Rose's Cottage & Flower Garden",
        "name_ko": "로즈 할머니의 코티지와 정원",
        "tier": "Tier 1: Home Expansion",
        "location_token": "Charming stone-and-timber countryside cottage with climbing roses, brick garden path, apple trees, and cozy tea-time parlor interior",
        "era_note": "warm contemporary countryside cottage and lush garden",
        "views": [
            "Panel 1 (Top-Left): Wide exterior of a charming cream stone cottage with a painted sage-green front door, climbing pink roses, and white picket gate.",
            "Panel 2 (Top-Right): Eye-level sunny garden pathway lined with lavender, sunflowers, wooden shed, and leafy apple trees.",
            "Panel 3 (Bottom-Left): Cozy cottage kitchen table with porcelain teapot, fresh strawberries, glass jam jars, and checkered cotton tablecloth.",
            "Panel 4 (Bottom-Right): Soft golden-hour evening light across the cottage garden with warm glowing windows.",
        ],
    },
    {
        "id": "kitchen_birthday_party",
        "name": "Family Kitchen & Birthday Dining Room",
        "name_ko": "가족 주방과 생일 파티 식탁",
        "tier": "Tier 1: Home Expansion",
        "location_token": "Bright warm American family kitchen and wooden dining room table decorated with colorful paper bunting, birthday cake, and sunlit garden window",
        "era_note": "contemporary 2020s bright family kitchen and dining area",
        "views": [
            "Panel 1 (Top-Left): Wide sunlit family kitchen with wooden island, ceramic bowls, baking ingredients, and open glass door to the backyard.",
            "Panel 2 (Top-Right): Eye-level view of a cheerful wooden dining table set with colorful plates, cloth napkins, and paper bunting overhead.",
            "Panel 3 (Bottom-Left): Detail of a homemade frosted birthday cake with unlit colorful candles, wooden mixing spoon, and fresh fruit.",
            "Panel 4 (Bottom-Right): Warm cozy evening dining room lighting with glowing pendant lamp over the table.",
        ],
    },
    {
        "id": "indoor_swimming_pool",
        "name": "Community Indoor Swimming Pool",
        "name_ko": "지역 실내 수영장",
        "tier": "Tier 2: Community & Town",
        "location_token": "Bright clean community indoor swimming pool with turquoise tiled water, stainless-steel pool ladders, lane ropes, and large sunlit windows",
        "era_note": "contemporary clean community aquatic center",
        "views": [
            "Panel 1 (Top-Left): Wide interior of a bright indoor community swimming pool with shimmering turquoise water, tiled deck, and large glass windows overlooking trees.",
            "Panel 2 (Top-Right): Eye-level view along the shallow-end pool edge with stainless-steel handrails, colorful foam kickboards, and lane markers.",
            "Panel 3 (Bottom-Left): Close-up of crystal-clear rippling pool water reflecting ceiling skylights and crisp blue ceramic edge tiles.",
            "Panel 4 (Bottom-Right): Warm late-afternoon sunbeams slanting across the calm empty indoor swimming pool.",
        ],
    },
    {
        "id": "fairground_carnival",
        "name": "Town Fairground & Summer Carnival",
        "name_ko": "마을 축제 · 카니발 놀이공원",
        "tier": "Tier 2: Community & Town",
        "location_token": "Lively outdoor summer town fairground with classic striped canvas booths, duck-pond game stall, colorful bunting flags, and vintage Ferris wheel",
        "era_note": "contemporary sunny American summer town fairground",
        "views": [
            "Panel 1 (Top-Left): Wide sunny view of a cheerful community fairground with colorful striped canvas stalls, bunting flags, and a classic Ferris wheel against a blue sky.",
            "Panel 2 (Top-Right): Eye-level midway walkway lined with red-and-white game booths, wooden ring-toss counters, and plush prizes.",
            "Panel 3 (Bottom-Left): Close-up of a wooden carnival booth with floating yellow rubber ducks in a clear water trough and bamboo fishing poles.",
            "Panel 4 (Bottom-Right): Golden dusk twilight at the fairground with warm string bulbs and glowing Ferris wheel lights.",
        ],
    },
    {
        "id": "school_hall_stage",
        "name": "School Assembly Hall, Stage & Sports Field",
        "name_ko": "학교 강당 무대와 운동장",
        "tier": "Tier 2: Community & Town",
        "location_token": "Elementary school multipurpose hall with polished wood floor, velvet stage curtains, painted cardboard scenery, and grassy outdoor sports field",
        "era_note": "contemporary elementary school auditorium and sports field",
        "views": [
            "Panel 1 (Top-Left): Wide interior of a sunny elementary school hall with polished parquet floor and a raised wooden stage framed by deep-red curtains.",
            "Panel 2 (Top-Right): Eye-level view from the front row looking up at the school stage with handmade painted cardboard tree props and stage lights.",
            "Panel 3 (Bottom-Left): Outdoor grassy school sports field with white chalk track lines, soccer goalposts, and wooden bleachers.",
            "Panel 4 (Bottom-Right): Warm theatrical spotlighting on the empty school stage ready for an evening class play.",
        ],
    },
    {
        "id": "zoo_farm_animal_park",
        "name": "Safari Animal Park & Countryside Farm",
        "name_ko": "동물원 · 사파리 파크와 시골 농장",
        "tier": "Tier 2: Community & Town",
        "location_token": "Sunlit open-air wildlife park and countryside red-barn farm with split-rail wooden fences, hay bales, leafy enclosures, and winding gravel paths",
        "era_note": "contemporary sunlit animal park and countryside farm",
        "views": [
            "Panel 1 (Top-Left): Wide scenic view of a sunlit countryside red timber barn, golden wheat field, wooden fence, and distant rolling green hills.",
            "Panel 2 (Top-Right): Eye-level gravel pathway through a botanical wildlife park with natural rock enclosures, bamboo groves, and wooden viewing deck.",
            "Panel 3 (Bottom-Left): Close-up detail of rustic wooden fence posts, stacked golden hay bales, and a hand-built straw scarecrow in a vegetable patch.",
            "Panel 4 (Bottom-Right): Soft amber sunset light over the farm fields and wildlife park trees.",
        ],
    },
    {
        "id": "city_street_museum_london",
        "name": "Historic City Street, Double-Decker Bus & Museum",
        "name_ko": "도심 거리 · 빨간 2층 버스와 박물관",
        "tier": "Tier 2: Community & Town",
        "location_token": "Vibrant historic European/London-style city avenue with red double-decker bus, classical stone museum columns, cobbled plaza, and glass display galleries",
        "era_note": "contemporary historic city center and natural history museum",
        "views": [
            "Panel 1 (Top-Left): Wide city street view with classic red double-decker bus, Georgian limestone buildings, leafy plane trees, and stone crosswalk.",
            "Panel 2 (Top-Right): Eye-level view of a grand stone museum entrance with wide steps, arched wooden doors, and classical columns.",
            "Panel 3 (Bottom-Left): Bright museum gallery interior with wooden parquet floors, glass artifact cases, and soaring arched ceiling.",
            "Panel 4 (Bottom-Right): Atmospheric overcast late-afternoon city lights reflecting gently on damp stone pavement.",
        ],
    },
    {
        "id": "woodland_stream_camp",
        "name": "Woodland Trail, Babbling Stream & Campsite",
        "name_ko": "숲속 오솔길 · 시냇물과 캠핑장",
        "tier": "Tier 3: Nature & Seasons",
        "location_token": "Lush green deciduous woodland with dappled sunlight, clear rocky stream, sturdy oak tree with rope swing, and canvas dome tent in a meadow clearing",
        "era_note": "contemporary natural woodland, stream, and family campsite",
        "views": [
            "Panel 1 (Top-Left): Wide sunlit forest clearing beside a clear shallow pebble stream with mossy stones and overhanging oak branches.",
            "Panel 2 (Top-Right): Eye-level woodland trail winding through ferns, tall beech trees, and a thick rope swing hanging from a sturdy branch.",
            "Panel 3 (Bottom-Left): Cozy family campsite with a pitched green canvas tent, folded sleeping mats, wooden picnic log, and unlit stone fire ring.",
            "Panel 4 (Bottom-Right): Magical twilight in the forest clearing with warm lantern glow inside the tent under a deep-blue dusk sky.",
        ],
    },
    {
        "id": "snowy_village_ice_rink",
        "name": "Snowy Winter Village & Outdoor Ice Rink",
        "name_ko": "눈 내리는 겨울 마을과 아이스링크",
        "tier": "Tier 3: Nature & Seasons",
        "location_token": "Crisp winter village covered in fresh white snow with timber-framed cottages, pine trees, wooden sleds on a gentle hill, and gleaming frozen ice rink",
        "era_note": "crisp sunlit winter village and ice skating rink",
        "views": [
            "Panel 1 (Top-Left): Wide winter panorama of a snow-blanketed village with stone cottages, snow-laden evergreens, and a gentle sledding slope.",
            "Panel 2 (Top-Right): Eye-level view of a clean outdoor ice skating rink with wooden perimeter boards and pine trees around the edge.",
            "Panel 3 (Bottom-Left): Close-up detail of a cheerful freshly built snowman with carrot nose, pebble buttons, and knitted red scarf beside a wooden sled.",
            "Panel 4 (Bottom-Right): Cozy blue-hour winter evening with warm amber cottage windows and soft snowfall.",
        ],
    },
    {
        "id": "storm_flood_mountain",
        "name": "Mountain Peak, Stormy Skies & Flooded Valley",
        "name_ko": "산 정상 · 폭풍우 하늘과 범람한 계곡",
        "tier": "Tier 3: Nature & Seasons",
        "location_token": "Dramatic highland mountain ridge with stone trail, sweeping valley below, dramatic storm clouds, and rain-swollen river beside a stone bridge",
        "era_note": "dramatic natural mountain landscape and weather atmosphere",
        "views": [
            "Panel 1 (Top-Left): Wide vista from a rocky mountain summit overlooking misty green valleys, winding rivers, and distant peaks.",
            "Panel 2 (Top-Right): Eye-level stone mountain footpath bordered by heather, rugged boulders, and wooden trail marker.",
            "Panel 3 (Bottom-Left): Rain-swollen countryside stream rushing under an arched stone bridge with rain ripples on the water.",
            "Panel 4 (Bottom-Right): Dramatic clearing storm sky with golden sunbeams breaking through dark silver-gray clouds.",
        ],
    },
    {
        "id": "harbor_ocean_island",
        "name": "Harbor Pier, Tall Sailing Ship & Coral Island",
        "name_ko": "항구 부두 · 범선과 보물섬 바다",
        "tier": "Tier 3: Nature & Seasons",
        "location_token": "Picturesque coastal wooden harbor pier, classic wooden sailing ship with canvas sails, turquoise tropical cove, and sunlit underwater coral reef",
        "era_note": "natural maritime harbor, classic wooden ship, and tropical island",
        "views": [
            "Panel 1 (Top-Left): Wide coastal harbor with weathered wooden pier, bobbing wooden boats, white lighthouse on headland, and gulls overhead.",
            "Panel 2 (Top-Right): Eye-level view aboard a classic wooden tall-ship deck with coiled hemp ropes, brass ship's wheel, and billowing cream sails.",
            "Panel 3 (Bottom-Left): Sun-dappled turquoise shallow reef and sandy tropical island beach with palm trees and smooth driftwood.",
            "Panel 4 (Bottom-Right): Warm golden sunset reflecting across calm ocean swells and the silhouette of a wooden sailing ship.",
        ],
    },
    {
        "id": "medieval_castle_forest",
        "name": "Medieval Stone Castle & Sherwood Forest",
        "name_ko": "중세 석조 성채와 깊은 숲",
        "tier": "Tier 4: Stage 5–8 Adventure Worlds",
        "location_token": "Authentic medieval limestone castle with crenellated battlements, wooden drawbridge, cobbled courtyard, arched great hall, and ancient mossy oak forest",
        "era_note": "authentic historical medieval European castle and ancient woodland",
        "views": [
            "Panel 1 (Top-Left): Wide exterior of a grand medieval limestone castle on a grassy hill with moat, timber drawbridge, and stone towers.",
            "Panel 2 (Top-Right): Eye-level cobbled castle courtyard with wooden market stalls, arched stone gateways, and hanging cloth banners (no text).",
            "Panel 3 (Bottom-Left): Sunlit medieval stone great hall interior with long oak banquet table, tapestries, and iron candelabra.",
            "Panel 4 (Bottom-Right): Ancient mist-filled oak forest glade at dusk with shafts of golden light piercing dense canopy.",
        ],
    },
    {
        "id": "ancient_egypt_rome_greece",
        "name": "Ancient Mediterranean: Egypt, Rome & Greece",
        "name_ko": "고대 이집트 · 로마 · 그리스 유적지",
        "tier": "Tier 4: Stage 5–8 Adventure Worlds",
        "location_token": "Authentic sunlit ancient Mediterranean stone architecture: golden limestone pyramids along the Nile, Roman marble colonnade forum, and Greek outdoor amphitheater",
        "era_note": "authentic historical ancient Egypt, Rome, and Greece living architecture",
        "views": [
            "Panel 1 (Top-Left): Wide golden desert panorama with ancient smooth-cased limestone pyramids, palm-lined Nile riverbank, and clear azure sky.",
            "Panel 2 (Top-Right): Eye-level ancient Roman paved stone street with warm terracotta roof tiles, marble columns, and clay amphorae.",
            "Panel 3 (Bottom-Left): Sun-drenched ancient Greek stadium and marble colonnade surrounded by olive trees and cypress hills.",
            "Panel 4 (Bottom-Right): Warm desert sunset casting long dramatic shadows across sandstone temple columns.",
        ],
    },
    {
        "id": "ancient_china_willow_garden",
        "name": "Traditional Chinese Courtyard & Willow Bridge",
        "name_ko": "전통 중국 정원과 버드나무 다리",
        "tier": "Tier 4: Stage 5–8 Adventure Worlds",
        "location_token": "Serene traditional Chinese classical garden with curved red-lacquered wooden footbridge over koi pond, weeping willows, tiled pavilion roofs, and red silk lanterns",
        "era_note": "authentic historical traditional Chinese garden and pavilion",
        "views": [
            "Panel 1 (Top-Left): Wide classical Chinese garden with curved wooden bridge arching over a tranquil lotus pond and weeping willow trees.",
            "Panel 2 (Top-Right): Eye-level stone courtyard with curved gray-tiled eaves, carved wooden lattice doors, and potted bonsai.",
            "Panel 3 (Bottom-Left): Close-up detail of red silk festive lanterns, blue-and-white porcelain vase, and mossy garden stepping stones.",
            "Panel 4 (Bottom-Right): Warm evening twilight with glowing red lanterns reflecting softly on the still willow pond.",
        ],
    },
    {
        "id": "victorian_london_viking_village",
        "name": "Victorian Cobble Street & Viking Fjord Village",
        "name_ko": "빅토리아 시대 거리와 바이킹 피오르드 마을",
        "tier": "Tier 4: Stage 5–8 Adventure Worlds",
        "location_token": "Atmospheric historical European settings: 19th-century Victorian cobbled London lane with iron gas lamps, and Nordic coastal Viking timber longhouse beside a misty fjord",
        "era_note": "authentic historical Victorian London and Nordic Viking coastal village",
        "views": [
            "Panel 1 (Top-Left): Wide 19th-century Victorian cobbled street with brick townhouses, iron railings, and classic black gas streetlamps.",
            "Panel 2 (Top-Right): Eye-level Victorian kitchen and parlor interior with cast-iron hearth, brass kettle, and heavy draped curtains.",
            "Panel 3 (Bottom-Left): Scenic Nordic coastal fjord with wooden Viking longhouse, turf roof, and carved wooden longship moored at the shore.",
            "Panel 4 (Bottom-Right): Misty atmospheric dusk with warm amber gas-lamp glow along wet Victorian cobblestones.",
        ],
    },
    {
        "id": "jungle_dinosaur_outback",
        "name": "Tropical Jungle, Prehistoric Valley & Outback",
        "name_ko": "열대 정글 · 공룡 계곡과 호주 아웃백",
        "tier": "Tier 4: Stage 5–8 Adventure Worlds",
        "location_token": "Lush prehistoric fern-filled rainforest canopy, mist-shrouded volcanic valley, and sun-baked red-earth Australian Outback eucalyptus bushland",
        "era_note": "authentic cinematic natural wilderness: tropical jungle and red-earth outback",
        "views": [
            "Panel 1 (Top-Left): Wide prehistoric misty valley with giant tree ferns, winding river, and distant volcanic ridge under dramatic clouds.",
            "Panel 2 (Top-Right): Eye-level dense tropical rainforest trail with hanging vines, broad emerald palm leaves, and wild orchids.",
            "Panel 3 (Bottom-Left): Sunlit red-ochre Australian Outback track lined with eucalyptus gum trees and rugged sandstone boulders.",
            "Panel 4 (Bottom-Right): Golden tropical sunbeams filtering through damp jungle mist at dawn.",
        ],
    },
    {
        "id": "red_planet_inventor_lab",
        "name": "Red Planet Mars & Sci-Fi Inventor Workshop",
        "name_ko": "붉은 행성 화성과 발명가 연구실",
        "tier": "Tier 4: Stage 5–8 Adventure Worlds",
        "location_token": "Cinematic rocky rust-red Martian canyon landscape with silver exploration rover, paired with a warm brass-and-glass inventor workshop filled with prisms and gears",
        "era_note": "cinematic live-action sci-fi planet surface and tactile practical inventor workshop",
        "views": [
            "Panel 1 (Top-Left): Wide cinematic Mars red-rock desert landscape with layered rust-orange canyons, fine red dust, and pale dusty-pink sky.",
            "Panel 2 (Top-Right): Eye-level view of a practical metallic space exploration habitat dome and wheeled rover resting on Martian gravel.",
            "Panel 3 (Bottom-Left): Warm tactile inventor's workshop with oak workbenches, glass prisms casting rainbows, brass telescopes, and copper coils.",
            "Panel 4 (Bottom-Right): Dramatic twilight on the Red Planet with glowing habitat portholes under a starry dusk horizon.",
        ],
    },
]


def map_book_entities(title: str, stage_id: str):
    """Map any of the 251 ORT storybooks to exact character_ids and background_ids."""
    t = title.lower()
    chars = set()
    bgs = set()

    # Core family presence by title cues or default
    if any(k in t for k in ["kipper", "sam", "diary", "birthday", "laces", "tooth", "clown", "trolls", "giant", "balloon"]):
        chars.update(["sam", "maya", "leo", "pip"])
    if any(k in t for k in ["biff", "aeroplane"]):
        chars.update(["maya", "leo", "dad_daniel"])
    if any(k in t for k in ["chip", "robot"]):
        chars.update(["leo", "maya", "dad_daniel"])
    if any(k in t for k in ["floppy", "dog", "puppy", "bone", "bark", "bath", "skateboard"]):
        chars.update(["pip", "maya", "leo", "sam"])
    if any(k in t for k in ["mum", "mom", "present for mum", "rescue"]):
        chars.add("mom_hannah")
    if any(k in t for k in ["dad", "presents for dad", "jacket", "run"]):
        chars.add("dad_daniel")
    if any(k in t for k in ["gran", "glasses", "highland", "rotten apples"]):
        chars.update(["grandma_rose", "maya", "leo", "sam"])
    if any(k in t for k in ["cat", "kitten", "catkin"]):
        chars.update(["whiskers_cat", "pip", "maya", "leo"])
    if any(k in t for k in ["baby", "wedding", "baby-sitter"]):
        chars.update(["aunt_claire", "baby_lily", "mom_hannah", "dad_daniel", "grandpa_arthur"])
    if any(k in t for k in ["bully", "go-kart", "tug of war", "race"]):
        chars.update(["owen_blake", "noah", "leo", "maya"])
    if any(k in t for k in ["play", "classroom", "book week", "homework", "outing", "pool", "olympic", "swimming"]):
        chars.update(["ms_carter", "maya", "leo", "noah", "chloe"])
    if any(k in t for k in ["goal", "tug of war", "barbecue", "sports", "olympic"]):
        chars.add("mr_henderson")
    if any(k in t for k in ["shop", "trolley", "pet shop", "jumble", "pocket money", "picture book", "london", "museum"]):
        chars.add("mrs_chen")
    if any(k in t for k in ["fire", "rescue", "flood", "helicopter", "storm", "bush fire", "ship in trouble"]):
        chars.add("officer_garcia")
    if any(k in t for k in ["birthday", "nobody wanted", "clown", "spots", "hiccups", "ball pit"]):
        chars.add("tessa_brooks")
    if any(k in t for k in ["red planet", "submarine", "rainbow machine", "drawing", "jigsaw", "robot", "camcorder", "kid rocket"]):
        chars.add("dev_patel")
    if any(k in t for k in ["chinese", "willow", "orchid", "london", "dragon dance", "egyptian", "riddle"]):
        chars.add("priya_nair")
    if any(k in t for k in ["pirate", "treasure", "crab island", "sea mystery", "viking", "ship", "waves"]):
        chars.add("captain_vance")
    if any(k in t for k in ["vanishing", "rainbow", "victorian", "egyptian", "roman", "what was it like", "shiny key", "lost key"]):
        chars.add("professor_aldridge")
    if any(k in t for k in ["castle", "princess", "crown", "robin hood", "sleeping beauty", "dragon tree", "king of the castle"]):
        chars.add("lady_eleanor")
    if any(k in t for k in ["breakfast", "what was it like", "wedding"]):
        chars.add("grandpa_arthur")

    # Default core cast if sparse
    if not chars:
        chars.update(["maya", "leo", "sam", "pip", "mom_hannah", "dad_daniel"])
    else:
        # Ensure at least the twin protagonists or Sam are anchored
        if not ({"maya", "leo", "sam"} & chars):
            chars.update(["maya", "leo"])

    # Stage 5-8 Magic Key / Adventure books always include kids_bedroom_magic_portal if adventure-themed
    adventure_keywords = [
        "adventure", "pirate", "dragon", "castle", "whatsit", "underground", "vanishing",
        "monster", "noah", "sleeping beauty", "trolls", "safari", "orchid", "crab island",
        "giant", "dinosaurs", "robin hood", "princess", "stolen crown", "olympic",
        "red planet", "jungle", "willow pattern", "submarine", "gold", "riddle stone",
        "kidnappers", "rainbow machine", "flying carpet", "genie", "magic", "key"
    ]
    is_magic_adventure = stage_id in ("STAGE_5", "STAGE_6", "STAGE_7", "STAGE_8") and any(k in t for k in adventure_keywords)
    if is_magic_adventure:
        bgs.add("kids_bedroom_magic_portal")

    # Background matching
    if any(k in t for k in ["sandcastle", "sand", "crab", "seaside", "gulls", "seal pup", "hole in the sand"]):
        bgs.add("beach_shore")
    if any(k in t for k in ["pirate", "crab island", "treasure chest", "ship", "submarine", "sea mystery", "waves"]):
        bgs.add("harbor_ocean_island")
    if any(k in t for k in ["pool", "swimming"]):
        bgs.add("indoor_swimming_pool")
    if any(k in t for k in ["park", "swing", "duck", "mud", "skip", "goal", "trampoline", "balloon", "go-kart", "skateboard"]):
        bgs.add("oak_park")
    if any(k in t for k in ["shop", "trolley", "pet shop", "jumble", "ice cream", "new trainers", "pocket money", "swap"]):
        bgs.add("pet_shop_street")
    if any(k in t for k in ["classroom", "homework", "bully", "book week", "picture book", "enormous picture", "new classroom"]):
        bgs.add("grade1_classroom")
    if any(k in t for k in ["play", "tug of war", "band", "steel band", "race", "fancy dress", "look smart", "clown"]):
        bgs.add("school_hall_stage")
    if any(k in t for k in ["hook a duck", "carnival", "adventure park", "ball pit", "bowling", "flying circus", "bull"]):
        bgs.add("fairground_carnival")
    if any(k in t for k in ["zoo", "safari", "monkey", "gorilla", "minibeast", "scarecrow", "rats", "caterpillar", "bug hunt", "egg"]):
        bgs.add("zoo_farm_animal_park")
    if any(k in t for k in ["bus", "london", "motorway", "wedding", "important case", "journey", "outing", "got a job"]):
        bgs.add("city_street_museum_london")
    if any(k in t for k in ["house for sale", "new house", "come in", "secret room", "wet paint", "broken roof", "power cut", "in the dark", "underground"]):
        bgs.add("new_house_attic_secret_room")
    if any(k in t for k in ["gran", "rotten apples", "haggis", "highland", "flowers", "garden"]):
        bgs.add("grandma_cottage_garden")
    if any(k in t for k in ["party", "birthday", "strawberry jam", "gingerbread", "breakfast", "presents", "candle", "barbecue"]):
        bgs.add("kitchen_birthday_party")
    if any(k in t for k in ["tent", "camping", "stream", "pond", "rope swing", "new trees", "den", "walk in the sun", "stuck in the mud", "frog"]):
        bgs.add("woodland_stream_camp")
    if any(k in t for k in ["snow", "ice rink", "cold day", "christmas", "foggy"]):
        bgs.add("snowy_village_ice_rink")
    if any(k in t for k in ["storm", "mountain", "weather", "flood", "bush fire", "got wet", "helicopter", "fire"]):
        bgs.add("storm_flood_mountain")
    if any(k in t for k in ["castle", "dragon tree", "dragons", "robin hood", "princess", "crown", "sleeping beauty", "king of the castle", "trolls", "giant"]):
        bgs.add("medieval_castle_forest")
    if any(k in t for k in ["egyptian", "roman", "olympic", "riddle stone"]):
        bgs.add("ancient_egypt_rome_greece")
    if any(k in t for k in ["chinese", "willow pattern", "dragon dance"]):
        bgs.add("ancient_china_willow_garden")
    if any(k in t for k in ["victorian", "viking", "what was it like", "kidnappers"]):
        bgs.add("victorian_london_viking_village")
    if any(k in t for k in ["jungle", "dinosaurs", "australian", "orchid", "noah"]):
        bgs.add("jungle_dinosaur_outback")
    if any(k in t for k in ["red planet", "rainbow machine", "vanishing cream", "flying carpet", "genie", "whatsit", "stars", "kid rocket"]):
        bgs.add("red_planet_inventor_lab")

    if not bgs:
        bgs.add("home_backyard")

    return sorted(chars), sorted(bgs)


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    base = json.loads(BASE_CHARS_PATH.read_text(encoding="utf-8"))
    generated_at = datetime.now(timezone.utc).isoformat()

    storybooks = [f for f in manifest["files"] if f["book_type"] == "storybook"]

    matrix = []
    char_books = defaultdict(list)
    bg_books = defaultdict(list)

    for b in storybooks:
        cids, bgids = map_book_entities(b["title"], b["stage_id"])
        rec = {
            "book_id": b["book_id"],
            "stage_id": b["stage_id"],
            "stage_label": b["stage_label"],
            "source_book_code": b["source_book_code"],
            "title": b["title"],
            "page_count": b["page_count"],
            "character_ids": cids,
            "background_ids": bgids,
        }
        matrix.append(rec)
        for cid in cids:
            char_books[cid].append(f"{b['source_book_code']}:{b['title']}")
        for bgid in bgids:
            bg_books[bgid].append(f"{b['source_book_code']}:{b['title']}")

    # 1. Save 251-book entity matrix JSON & CSV
    (CONSISTENCY_DIR / "all_251_books_entity_matrix.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "generated_at": generated_at,
                "total_storybooks_analyzed": len(matrix),
                "total_characters": len(base["characters"]) + len(NEW_CHARACTERS),
                "total_backgrounds": len(base["backgrounds"]) + len(NEW_BACKGROUNDS),
                "books": matrix,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    with open(CONSISTENCY_DIR / "all_251_books_entity_matrix.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["book_id", "stage_label", "source_book_code", "title", "page_count", "character_ids", "background_ids"])
        for r in matrix:
            w.writerow([
                r["book_id"], r["stage_label"], r["source_book_code"], r["title"],
                r["page_count"], ";".join(r["character_ids"]), ";".join(r["background_ids"])
            ])

    # 2. Build expanded characters_expanded.json (10 existing + 14 new = 24)
    all_chars = []
    for c in base["characters"]:
        entry = dict(c)
        entry["source_origin"] = "existing_ort_lf_g1_characters"
        entry["asset_status"] = "generated"
        entry["book_appearance_count"] = len(char_books[entry["id"]])
        entry["sample_books"] = char_books[entry["id"]][:12]
        all_chars.append(entry)

    for nc in NEW_CHARACTERS:
        entry = dict(nc)
        entry["source_origin"] = "new_stage1p_to_8_expansion"
        entry["asset_status"] = "prompt_ready"
        entry["sheet"] = f"sheets_individual/{entry['id']}.png"
        entry["turnaround_prompt"] = make_turnaround_prompt(entry["name"], entry["visual"])
        entry["book_appearance_count"] = len(char_books[entry["id"]])
        entry["sample_books"] = char_books[entry["id"]][:12]
        all_chars.append(entry)

    # Height lineups (1 existing + 2 new cohorts of <= 10 chars each per meta-page rule)
    new_ext_family_friends = [c for c in all_chars if c["id"] in {
        "grandpa_arthur", "aunt_claire", "owen_blake", "dev_patel", "priya_nair", "tessa_brooks", "baby_lily", "whiskers_cat"
    }]
    new_comm_adventure = [c for c in all_chars if c["id"] in {
        "captain_vance", "officer_garcia", "mr_henderson", "professor_aldridge", "lady_eleanor", "mrs_chen"
    }]

    height_sheets = list(base["heightSheets"])
    height_sheets[0]["asset_status"] = "generated"
    height_sheets.append({
        "id": "cast_lineup_extended_8",
        "title": "확장 가족·친구·반려동물 8인 실사 키 비교 라인업 (175cm → 26cm)",
        "path": "height_sheets/cast_lineup_extended_8.png",
        "asset_status": "prompt_ready",
        "lineup": [c["id"] for c in sorted(new_ext_family_friends, key=lambda x: x["height_cm"], reverse=True)],
        "prompt": make_height_sheet_prompt(new_ext_family_friends),
    })
    height_sheets.append({
        "id": "cast_lineup_community_adventure_6",
        "title": "학교·지역사회·모험 6인 실사 키 비교 라인업 (181cm → 161cm)",
        "path": "height_sheets/cast_lineup_community_adventure_6.png",
        "asset_status": "prompt_ready",
        "lineup": [c["id"] for c in sorted(new_comm_adventure, key=lambda x: x["height_cm"], reverse=True)],
        "prompt": make_height_sheet_prompt(new_comm_adventure),
    })

    heights_cm = {c["id"]: c["height_cm"] for c in sorted(all_chars, key=lambda x: x["height_cm"], reverse=True)}

    chars_expanded = {
        "project": "ORT Series (Stage 1+–8 · 251 Books) — Expanded Photorealistic Character Consistency Bible",
        "generated_at": generated_at,
        "meta_standards": {
            "character_consistency_meta": "https://kingspledu.github.io/character-consistency-meta/",
            "illustration_pipeline_meta": "https://kingspledu.github.io/reading-illustration-pipeline-meta/",
            "background_consistency_meta": "https://kingspledu.github.io/background-consistency-meta/",
            "base_characters_page": "https://kingspledu.github.io/ort-lf-g1-characters/",
        },
        "era": base["era"],
        "style_core": STYLE_CORE,
        "summary": {
            "total_characters": len(all_chars),
            "existing_characters": len(base["characters"]),
            "new_characters_added": len(NEW_CHARACTERS),
            "total_height_lineups": len(height_sheets),
            "storybooks_covered": len(matrix),
        },
        "heightSheets": height_sheets,
        "heightsCm": heights_cm,
        "characters": all_chars,
    }
    (CONSISTENCY_DIR / "characters_expanded.json").write_text(
        json.dumps(chars_expanded, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # 3. Build expanded backgrounds_expanded.json (5 existing + 19 new = 24)
    all_bgs = []
    for b in base["backgrounds"]:
        entry = dict(b)
        entry["tier"] = "Tier 0: Existing Core (ort-lf-g1-characters)"
        entry["source_origin"] = "existing_ort_lf_g1_characters"
        entry["asset_status"] = "generated"
        entry["book_count"] = len(bg_books[entry["id"]])
        entry["sample_books"] = bg_books[entry["id"]][:15]
        all_bgs.append(entry)

    for nb in NEW_BACKGROUNDS:
        entry = {
            "id": nb["id"],
            "name": nb["name"],
            "name_ko": nb["name_ko"],
            "tier": nb["tier"],
            "source_origin": "new_stage1p_to_8_expansion",
            "asset_status": "prompt_ready",
            "location_token": nb["location_token"],
            "sheet": f"backgrounds_4view/{nb['id']}.png",
            "views": nb["views"],
            "prompt_4view": make_bg_4view_prompt(nb["era_note"], nb["views"]),
            "book_count": len(bg_books[nb["id"]]),
            "sample_books": bg_books[nb["id"]][:15],
        }
        all_bgs.append(entry)

    bgs_expanded = {
        "project": "ORT Series (Stage 1+–8 · 251 Books) — Expanded Photorealistic 4-View Background Consistency Bible",
        "generated_at": generated_at,
        "meta_standards": chars_expanded["meta_standards"],
        "style_core": STYLE_CORE,
        "canvas_spec": {
            "aspect_ratio": "16:9",
            "target_resolution": "1376x768",
            "layout": "2x2 four-panel grid in LEFT 86% + solid #FFFFFF watermark isolation margin in RIGHT 14%",
            "people_in_frame": 0,
            "text_in_frame": "strictly_none",
        },
        "summary": {
            "total_backgrounds": len(all_bgs),
            "existing_backgrounds": len(base["backgrounds"]),
            "new_backgrounds_added": len(NEW_BACKGROUNDS),
            "storybooks_covered": len(matrix),
        },
        "backgrounds": all_bgs,
    }
    (CONSISTENCY_DIR / "backgrounds_expanded.json").write_text(
        json.dumps(bgs_expanded, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("=== CONSISTENCY BIBLES BUILT ===")
    print(f"Storybooks mapped: {len(matrix)}/251")
    print(f"Characters: {len(all_chars)} (10 existing + {len(NEW_CHARACTERS)} new)")
    print(f"Height Lineups: {len(height_sheets)} (1 existing + 2 new)")
    print(f"Backgrounds: {len(all_bgs)} (5 existing + {len(NEW_BACKGROUNDS)} new)")
    print("\nTop 10 Characters by book appearances:")
    for c in sorted(all_chars, key=lambda x: x["book_appearance_count"], reverse=True)[:10]:
        print(f"  {c['id']:22s} ({c['height_cm']:3d}cm): {c['book_appearance_count']:3d} books")
    print("\nTop 12 Backgrounds by book appearances:")
    for b in sorted(all_bgs, key=lambda x: x["book_count"], reverse=True)[:12]:
        print(f"  {b['id']:32s}: {b['book_count']:3d} books")


if __name__ == "__main__":
    main()
