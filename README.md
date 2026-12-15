# kalugin-antigravity-all

База правил и скиллов студии для Google Antigravity.

- `GEMINI.md` — постоянные глобальные правила: рынок РФ, 152-ФЗ, 38-ФЗ, хостинг, анти-ИИ фильтр, оригинальный ruleset Ponytail, правила хуков Impeccable. Приложения: Часть 1 навигатора и `reference/hooks.md` Impeccable дословно.
- `.agents/skills/<имя>/SKILL.md` — 82 скилла из 9 плагинов, вызов через `/<имя>`. Тексты и шапки оригинальные; меняются только пути (`/<плагин>:<скилл>` → `/<скилл>`, `${CLAUDE_SKILL_DIR}` → `.agents/skills/<скилл>`).
- `plugins/<плагин>/` — полные побайтные копии исходных плагинов: README, CHANGELOG, иконки, манифесты, hooks, tests, eval, docs, extension. Лежат вне `.agents/skills`, чтобы не мешать автообнаружению и лимитам размера скиллов.
- `tools/build_skills.py` — пересборка из установленных плагинов Claude:
  `python3 tools/build_skills.py <папка synced-плагинов> . <навигатор.md>`

Скрипты Impeccable вызываются как `.agents/skills/impeccable/scripts/impeccable`, то есть из корня этого рабочего пространства. Если скиллы поставлены глобально, путь нужно заменить.
