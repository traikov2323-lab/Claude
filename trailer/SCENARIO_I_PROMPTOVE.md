# „ПОСЛЕДНИЯТ ЗАЛЕЗ“ — AI сериал (сезон 1)

**Жанр:** екшън · романтика · трилър
**Място:** Черноморието (стар град на полуостров, пристанище, яхти)
**Логлайн:** Бивш командос, който се е заклел никога повече да не стреля, вози туристи с лодката си. Една вечер на борда се качва журналистка, която бяга с флашка. На флашката е цялата схема за контрабанда на най-опасния човек на брега.
**Слоган:** *„Някои любови започват с поглед. Тази започна с изстрел.“*

> Всички актьори и герои по-долу са **измислени**. Не съществуват реални хора с тези лица и имена.

---

## Актьорски състав (AI)

| Актьор (AI) | Герой | Визия (за промпта — копирай я *дословно* във всяка сцена за постоянство на лицето) |
|---|---|---|
| **Дамян Костов** | Виктор „Вик“ Стоянов, бивш командос, капитан на чартърна лодка | `a rugged man in his late 30s, short dark wavy hair, thick dark stubble, strong jaw, intense brown eyes, small scar on his left eyebrow, white linen shirt with rolled sleeves` |
| **Мира Радева** | Елена Маринова, разследваща журналистка | `a striking woman around 30, long dark brown curly hair, olive skin, green eyes, flowing rust-red silk dress` |
| **Константин Вълчев** | „Белия“, бос на пристанището | `a silver-haired man in his 50s, neatly trimmed white beard, cold pale blue eyes, immaculate white suit` |

**Съвет за постоянни лица:** първо генерирай по един портрет (character sheet) на всеки герой. После го подавай като `image_references` или `start_image` във всяка видео сцена.

---

## Трейлър: 10 сцени (~60 сек, 16:9)

Обща добавка към всеки промпт:
`cinematic, anamorphic widescreen, 35mm film grain, teal and orange grade, shallow depth of field, photorealistic`

| # | Сек | Сцена | Промпт (EN, за Seedance / Higgsfield) |
|---|---|---|---|
| 1 | 0–5 | Залез над стария град | `Slow drone push-in over an old Black Sea town on a rocky peninsula at golden sunset, wooden houses with red tile roofs, small harbor, white luxury yacht offshore, sun touching the sea` |
| 2 | 5–10 | Елена бяга по крайбрежната | `[ЕЛЕНА] walks fast along a stone seaside promenade at golden hour, wind in her hair, glances back over her shoulder in fear, clutching a small black USB drive, tracking shot` |
| 3 | 10–15 | Вик на лодката | `[ВИК] on the deck of an old wooden charter boat at sunset lowers binoculars and looks toward the shore with suspicion, sea spray, slow dolly in` |
| 4 | 15–20 | Белия | `Night, [БЕЛИЯ] sits on the aft deck of a luxury yacht, lights a cigar, two armed bodyguards behind him, he slowly smiles at camera, harbor lights on black water` |
| 5 | 20–25 | Срещата | `[ЕЛЕНА] jumps onto [ВИК]'s boat as it leaves the pier, he catches her arm, their eyes lock for a long moment, sunset backlight` |
| 6 | 25–30 | Романтика под дъжда | `Night, heavy rain in a narrow old-town street, [ВИК] and [ЕЛЕНА] soaked, foreheads touching, his hand on her cheek, warm street lamps and red neon reflections, slow orbit camera` |
| 7 | 30–35 | Престрелка в пристанището | `Night industrial port with shipping containers, [ВИК] crouches behind a black car and fires a pistol, muzzle flashes, car window glass shatters in slow motion, sparks, wet asphalt` |
| 8 | 35–40 | Гонка с лодки | `Night speedboat chase on the sea, huge white spray, red flare smoke, gunfire from a pursuing boat, handheld low angle` |
| 9 | 40–45 | Елена с пистолет | `Extreme close-up of [ЕЛЕНА] with a small cut on her cheek, raising a pistol with both hands, rain and smoke, flashing blue police lights and orange firelight on her face` |
| 10 | 45–52 | Експлозия + финал | `The luxury yacht explodes in a giant orange fireball at night; cut to dawn: silhouettes of a man and a woman holding hands on a cliff above the sea as the burning yacht sinks far away` |
| — | 52–60 | Заглавие | Използвай заглавната карта „ПОСЛЕДНИЯТ ЗАЛЕЗ“ от готовия 4K тийзър |

---

## Монтаж на ритъма (от тийзъра)
1. Спокойствие: вълни, залез, тих дрон.
2. Напрежение: черен екран, текст, сърдечен ритъм.
3. **Изстрел** и спукано стъкло: „…до тази нощ.“
4. Представяне на героите с тежки „браам“ удари.
5. Бързи кадри през ~0,5 сек, по един изстрел на всеки кадър: ЛЮБОВ. ПРЕДАТЕЛСТВО. КУРШУМИ. ОТМЪЩЕНИЕ.
6. Експлозия, после рязка тишина.
7. Пиано: „Някои любови започват с поглед…“ — изстрел — „…Тази започна с изстрел.“
8. Златно заглавие, жарава, „Нов епизод всяка седмица“.

---

## Качество 4K
- **Seedance 2.5** в Higgsfield поддържа директно `resolution: 4k` (до 30 сек на клип).
- Ориентировъчна цена в Higgsfield: около **420 кредита за 15 сек в 4K**, около **35 кредита за 5 сек в 720p**.
- Икономичен вариант: генерирай всичко в 720p/1080p (`draft` 480p за проба). Финализирай в 4K само одобрените сцени (`draft_job_id`).

## Файлове
- `Posledniyat_Zalez_teaser_4K.mp4` — тийзър на заглавната последователност, 3840×2160, 24 fps, 48 сек, със звук.
- `render.py` и `sound.py` — изходен код на картината и звука. Може да се рендира отново или да се промени.
