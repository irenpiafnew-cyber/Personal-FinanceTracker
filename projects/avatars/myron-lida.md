# Мирон і Ліда — 3D-мультик-пара для серії «Дід і радіо»

Жанр: AI-мультик у стилі повнометражної 3D-анімації (як у трендових TikTok-роликах з літніми парами), **але свої персонажі й своя локація** — не копія чужого каналу.

## Паспорт: дід Мирон
| | Опис | EN-ключ |
|---|---|---|
| Вік / вайб | 75, стрункий, середнього зросту — лише трохи вищий за Ліду (її дулька на рівні його підборіддя), жартівник | slim elderly man of average height |
| Обличчя | довгий ніс, кущасті білі брови, хитрі очі | long nose, bushy white eyebrows, mischievous eyes |
| Волосся | лисина, пухнасті білі пасма з боків | bald head with fluffy white side tufts |
| ⭐ Фірмова деталь | **величезні білі закручені вуса** + круглі окуляри в черепаховій оправі | huge white curled handlebar moustache, round tortoiseshell glasses |
| Одяг | гірчичний в'язаний кардиган, біла сорочка, коричневі вельветові штани, **яскраво-червоні вовняні шкарпетки** в повстяних капцях | mustard knitted cardigan, white shirt, brown corduroy trousers, bright red wool socks, brown felt slippers |
| Палітра | `#D9A331` гірчиця · `#C8322B` червоний · `#6B4A2E` коричневий | |
| Характер | пустун, романтик, танцюрист | |

**Ключова фраза (дослівно в кожен промпт):**
`Myron, a slim elderly man of average height (only slightly taller than Lida) with a bald head and fluffy white side tufts, a huge white curled handlebar moustache, round tortoiseshell glasses, a mustard knitted cardigan over a white shirt, brown corduroy trousers and bright red wool socks in brown felt slippers`

## Паспорт: баба Ліда
| | Опис | EN-ключ |
|---|---|---|
| Вік / вайб | 72, маленька й кругленька, сувора лише на 5 секунд | short plump elderly woman |
| Обличчя | рум'яні круглі щоки, кирпатий ніс, «я все бачу» погляд | rosy round cheeks, button nose |
| Волосся | срібно-біла дулька | silver-white hair in a high bun |
| ⭐ Фірмова деталь | **червона стрічка в дульці** + червоні окуляри «котяче око» на ланцюжку з намистин | red ribbon in the bun, red cat-eye glasses on a beaded chain |
| Одяг | бузкова домашня сукня, **вишневий фартух у білий горошок**, пухнасті рожеві капці | lilac house dress, cherry-red apron with white polka dots, fluffy pink slippers |
| Палітра | `#B7A3D6` бузок · `#B3202E` вишня · `#F4F1EA` біле | |
| Характер | господиня, гостра на язик, ніжна | |

**Ключова фраза:**
`Lida, a short plump elderly woman with silver-white hair in a high bun tied with a red ribbon, red cat-eye glasses on a beaded chain, rosy round cheeks, a lilac house dress under a cherry-red apron with white polka dots, and fluffy pink slippers`

## Третій герой — кіт Пиріжок
Рудий пухкий кіт, напівзаплющені очі, сидить на полиці біля радіо. Рятує фінали (петля, «кіт усе зіпсував / врятував»).
`Pyrizhok, a fat fluffy ginger cat with half-closed sleepy eyes`

## Локація (одна на всю серію — як у референсі)
`a cozy retro Ukrainian kitchen in warm morning sunlight: white tiled stove, embroidered towels with red patterns, sunflowers in a glass jar, enamel teapot with red dots, a wooden table dusted with flour with a tray of dumplings, an old wooden radio on a shelf`

## Стиль (хвіст кожного промпту)
`3D animated feature film style, soft stylized characters with exaggerated proportions, big expressive eyes, subsurface skin, warm cinematic lighting, shallow depth of field, highly detailed fabric and hair textures`

Negative: `photorealistic, extra fingers, distorted face, text, watermark, logo, extra people`

## Узгодженість (головне в цьому жанрі)
1. **Спершу 3 референси** (`myron-lida/images.json`): Мирон на весь зріст, Ліда на весь зріст, порожня кухня. Обираємо найкращі → копіюємо поруч як `myron.png`, `lida.png`, `kitchen.png`.
2. **Усі кадри ролика** генеруються з цими трьома референсами (`@myron @lida @kitchen`) — тому обличчя, одяг і кухня не «пливуть».
3. Відео робимо **з картинки** (image-to-video), а не з тексту: модель анімує готовий кадр, а не вигадує героїв заново.
4. Фірмові деталі (вуса, червоні шкарпетки, стрічка, фартух у горошок) перевіряй на **кожному** кадрі.
