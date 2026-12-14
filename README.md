# kalugin-antigravity-all

База правил и скиллов студии для Google Antigravity.

- `GEMINI.md` — постоянные глобальные правила (рынок РФ, 152-ФЗ, 38-ФЗ, хостинг, анти-ИИ фильтр, Ponytail, проверки Impeccable).
- `.agents/skills/<имя>/SKILL.md` — 82 скилла из 9 плагинов, вызов через `/<имя>`.
- `tools/build_skills.py` — пересборка из установленных плагинов Claude:
  `python3 tools/build_skills.py <папка synced-плагинов> .agents/skills <навигатор.md>`

Скрипты Impeccable вызываются как `.agents/skills/impeccable/scripts/impeccable`, то есть из корня этого рабочего пространства. Если скиллы поставлены глобально, путь нужно заменить.
