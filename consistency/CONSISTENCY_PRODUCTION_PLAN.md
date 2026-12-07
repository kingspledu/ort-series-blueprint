# ORT Series (Stage 1+–8 · 251권) 실사 캐릭터 & 배경 일관성 소스 제작 계획서

- **기준 메타페이지 1 (캐릭터 실사 고정):** https://kingspledu.github.io/character-consistency-meta/
- **기준 메타페이지 2 (삽화 파이프라인 실사 고정):** https://kingspledu.github.io/reading-illustration-pipeline-meta/
- **기준 메타페이지 3 (배경 4뷰 실사 고정):** https://kingspledu.github.io/background-consistency-meta/
- **기존 베이스 자산:** https://kingspledu.github.io/ort-lf-g1-characters/ (실사 캐릭터 10인 + 키 라인업 1장 + 배경 4뷰 5종 기생성 완료)

---

## 1. 전체 251권 분석 요약 및 자산 확장 규모

| 구분 | 기존 (`ort-lf-g1-characters`) | 신규 추가 (Stage 1+–8 전수 분석) | 최종 합계 |
|---|---:|---:|---:|
| **캐릭터 단독 4뷰 시트 (16:9 중성 회색 스튜디오)** | 10명 (`generated`) | **14명** (`prompt_ready`) | **24명** |
| **키 비교 라인업 시트 (16:9, 그룹당 6~10명)** | 1장 (`10인`) | **2장** (`확장 8인` + `지역·모험 6인`) | **3장** |
| **배경 4뷰 로케이션 시트 (16:9 2×2 + 우측 14% 순백 여백)** | 5곳 (`generated`) | **19곳** (`prompt_ready`) | **24곳** |
| **전수 도서 매핑 매트릭스** | — | **251권 / 251권 100% 매핑 완료** | **251권** |

---

## 2. 캐릭터 일관성 소스 확장 내역 (기존 10인 + 신규 14인 = 24인)

### A. 기존 10인 (그대로 보존 · `ort-lf-g1-characters` 기생성)
`dad_daniel` (179cm), `ms_carter` (167cm), `mom_hannah` (165cm), `grandma_rose` (158cm), `noah` (129cm), `leo` (124cm), `maya` (122cm), `chloe` (120cm), `sam` (108cm), `pip` (32cm)

### B. 신규 추가 14인 (Stage 1+–8 전권 커버)
1. **확장 친구·또래 (4명):**
   - `owen_blake` (136cm, 상급생 라이벌 — *The Bully, Go-kart Race, Tug of War*)
   - `dev_patel` (127cm, 과학·컴퓨터 단짝 — *Red Planet, Submarine Adventure, Rainbow Machine*)
   - `priya_nair` (123cm, 문화·탐험 반 친구 — *Chinese Adventure, Willow Pattern Plot, A Day in London*)
   - `tessa_brooks` (110cm, 샘의 5세 단짝 — *Kipper's Birthday, Nobody Wanted to Play, Kipper the Clown*)
2. **확장 가족·반려동물 (4명):**
   - `grandpa_arthur` (175cm, 할아버지 — *The Wedding, The Big Breakfast, What Was It Like*)
   - `aunt_claire` (163cm, 이모/새 아기 엄마 — *The Wedding, The New Baby, The Baby-sitter*)
   - `baby_lily` (72cm, 아기 사촌 — *The New Baby*)
   - `whiskers_cat` (26cm, 이웃집 치즈 태비 고양이 — *Go Away Cat, Catkin the Kitten, A Cat in the Tree*)
3. **학교·지역사회 어른 (3명):**
   - `officer_garcia` (178cm, 레인저/구조대원 — *Fire, Helicopter Rescue, Bush Fire, Flood, Ship in Trouble*)
   - `mr_henderson` (177cm, 체육 교사/노아 아빠 — *Goal, The Play, Tug of War, Olympic Adventure*)
   - `mrs_chen` (161cm, 상점 주인/사서 — *The Pet Shop, Shopping, Book Week, A Day in London*)
4. **Stage 5–8 모험·역사 핵심 아키타입 (3명):**
   - `captain_vance` (181cm, 선장/탐험가 — *Pirate Adventure, Crab Island, Treasure Chest, Viking Adventure*)
   - `professor_aldridge` (174cm, 발명가/역사학자 — *Vanishing Cream, Rainbow Machine, Victorian/Egyptian/Roman Adventure*)
   - `lady_eleanor` (166cm, 역사 왕족/공주 — *Castle Adventure, Laughing Princess, Stolen Crown 1–2, Robin Hood*)

### C. 키 비교 라인업 3종 (메타 규칙: 10~12명 단위 그룹화)
- **Lineup 1 (기생성):** `cast_lineup_all_10` (179cm → 32cm)
- **Lineup 2 (신규):** `cast_lineup_extended_8` (175cm Grandpa Arthur → 26cm Whiskers)
- **Lineup 3 (신규):** `cast_lineup_community_adventure_6` (181cm Captain Vance → 161cm Mrs. Chen)

---

## 3. 배경(로케이션) 일관성 소스 제작 계획 (기존 5곳 + 신규 19곳 = 24곳)

모든 신규 배경 19곳은 **`reading-illustration-pipeline-meta` 및 `background-consistency-meta` 실사 고정 규격**을 따릅니다:
- **스타일:** Photorealistic 35mm Kodak film photography (실사 고정 · 일러스트/애니/3D 금지)
- **캔버스:** 16:9 (`1376×768`) — **좌측 86%에 2×2 4뷰(Wide Master / Eye-Level / Material Detail / Lighting Mood)**, **우측 14%는 순백색(`#FFFFFF`) 워터마크 격리 여백**
- **인물·텍스트:** ZERO people, ZERO readable text/signs/labels

### Phase별 배경 생성 배치 계획 (Aside 6탭 라운드 로빈 · 1회 6~7장씩 안전 생성)

| 제작 Phase | 대상 티어 | 생성 수량 | 배경 ID 목록 |
|---|---|---:|---|
| **Batch BG-1** | Tier 1: 집·일상 확장 | 4장 | `new_house_attic_secret_room`, `kids_bedroom_magic_portal`, `grandma_cottage_garden`, `kitchen_birthday_party` |
| **Batch BG-2** | Tier 2: 지역·학교·도심 | 5장 | `indoor_swimming_pool`, `fairground_carnival`, `school_hall_stage`, `zoo_farm_animal_park`, `city_street_museum_london` |
| **Batch BG-3** | Tier 3: 자연·계절·해양 | 4장 | `woodland_stream_camp`, `snowy_village_ice_rink`, `storm_flood_mountain`, `harbor_ocean_island` |
| **Batch BG-4** | Tier 4: Stage 5–8 역사·모험 | 6장 | `medieval_castle_forest`, `ancient_egypt_rome_greece`, `ancient_china_willow_garden`, `victorian_london_viking_village`, `jungle_dinosaur_outback`, `red_planet_inventor_lab` |

---

## 4. 전체 실행 로드맵 (이미지 생성 → 크롭 → 웹 게시 → 본문 2×2 삽화 연동)

1. **Step 1 (캐릭터 14인 + 키 라인업 2장 생성):**
   - `consistency/characters_expanded.json`의 `asset_status == "prompt_ready"` 항목 16장을 Aside 6탭 순환(2.5~4.2초 지터 + 제한 감지 시 타 탭 자동 우회)으로 생성 → `sheets_individual/*.png` 및 `height_sheets/*.png` 저장.
2. **Step 2 (배경 4뷰 19장 생성 + 우측 14% 자동 절단):**
   - `consistency/backgrounds_expanded.json`의 `prompt_4view` 19장을 Batch BG-1~BG-4(4~6장 단위)로 생성 → Pillow 스크립트로 우측 14% 순백 워터마크 여백 자동 절단 후 `backgrounds_4view/*.png` 저장.
3. **Step 3 (`ort-lf-g1-characters` 또는 통합 일관성 웹페이지 업데이트 배포):**
   - 기존 10인/5배경 페이지에 신규 14인(총 24인), 키 라인업 3종, 배경 24곳 카드·라이트박스·프롬프트 복사 기능을 통합해 GitHub Pages 배포.
4. **Step 4 (251권 본문 2×2 장면 삽화 생성 시 자동 토큰 주입):**
   - `consistency/all_251_books_entity_matrix.json`을 조회해 각 책·장면의 `character_ids`와 `background_ids`에 해당하는 고정 영문 `prompt_token` 및 `location_token`을 자동 주입.
