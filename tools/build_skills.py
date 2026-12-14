#!/usr/bin/env python3
"""Собирает .agents/skills/ для Google Antigravity из установленных плагинов Claude."""
import json, re, shutil, sys
from pathlib import Path

S = Path(sys.argv[1])           # каталог synced-плагинов
OUT = Path(sys.argv[2])         # <repo>/.agents/skills
NAV = Path(sys.argv[3])         # навигатор
FD = '2ca4e30e-2482-4c94-8644-6c26adf27391'  # frontend-design

JUNK = {'.git', '.claude-plugin', 'node_modules', '.in_use', '__pycache__', '.DS_Store'}
PLUGINS = ['kalugin-studio', 'kalugin-extra', 'unslop', 'impeccable', 'emil', 'ponytail',
           'humanizer-ru', 'frontend-design', 'web-quality-skills']
SRC_OF = {p: S / (FD if p == 'frontend-design' else p) for p in PLUGINS}
NAME_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


def ignore(_d, names):
    return [n for n in names if n in JUNK]


def short(desc, limit=300):
    """1–2 предложения, не длиннее limit."""
    desc = ' '.join(desc.split()).strip('"\'')
    sents = re.split(r'(?<=[.!?])\s+', desc)
    out = sents[0]
    if len(sents) > 1 and len(out) + 1 + len(sents[1]) <= limit:
        out += ' ' + sents[1]
    if len(out) > limit:
        out = out[:limit].rsplit(' ', 1)[0].rstrip(',;:—-') + '…'
    return out


def split_fm(text):
    m = re.match(r'^---\n(.*?)\n---\n?', text, re.S)
    if not m:
        return {}, text
    fm, raw = {}, m.group(1)
    for line in raw.splitlines():
        km = re.match(r'^([A-Za-z_-]+):\s*(.*)$', line)
        if km:
            key = km.group(1); fm[key] = km.group(2)
        elif line.startswith((' ', '\t')) and fm:
            fm[key] += ' ' + line.strip()
    for k, v in fm.items():
        v = v.strip()
        if v in ('|', '>', '>-', '|-'):
            v = ''
        fm[k] = v.strip('"\'')
    return fm, text[m.end():]


def yq(s):
    return json.dumps(s, ensure_ascii=False)  # JSON-строка = валидный YAML double-quoted


# Ссылки вида /plugin:skill и «плагин:скилл» -> /skill (в Antigravity скиллы плоские)
PLUG_RE = re.compile(r'(?<![\w.])(?:kalugin-studio|kalugin-extra|unslop|impeccable|emil|ponytail|humanizer-ru|frontend-design|web-quality-skills):([a-z0-9-]+)')
REF_RE = re.compile(r'/impeccable:impeccable\s+(critique|audit|polish|'
                    r'shape|init|document|extract|bolder|quieter|distill|harden|onboard|animate|colorize|typeset|layout|delight|overdrive|clarify|adapt|optimize|live|generate)\b')


def fix_body(body, skill):
    body = REF_RE.sub(r'/impeccable-\1', body)
    body = PLUG_RE.sub(r'\1', body)
    body = body.replace('${CLAUDE_SKILL_DIR}', f'.agents/skills/{skill}')
    body = body.replace('${CLAUDE_PLUGIN_ROOT}/skills/impeccable', '.agents/skills/impeccable')
    body = body.replace('<skill-base-dir>', '.agents/skills/impeccable')
    body = body.replace('](../skills/impeccable/', '](../impeccable/')
    # telegram ссылается на скиллы, которых нет в этом наборе
    body = body.replace('[PostgreSQL](../postgresql/SKILL.md)', 'PostgreSQL (отдельного скилла нет)')
    body = body.replace('[FastAPI](../fastapi-api-layer/SKILL.md)', 'FastAPI (отдельного скилла нет)')
    return body


def write_skill(name, desc, body, extra_note=''):
    assert NAME_RE.match(name), name
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    body = fix_body(body, name).lstrip('\n')
    (d / 'SKILL.md').write_text(f'---\nname: {name}\ndescription: {yq(short(desc))}\n---\n\n{extra_note}{body}', encoding='utf-8')


def port_skill(src_dir, name=None, note=''):
    """Копирует папку скилла целиком и переписывает шапку SKILL.md."""
    name = name or src_dir.name
    dst = OUT / name
    if dst.exists():
        raise SystemExit(f'duplicate skill {name}')
    shutil.copytree(src_dir, dst, ignore=ignore)
    sk = dst / 'SKILL.md'
    fm, body = split_fm(sk.read_text(encoding='utf-8'))
    sk.unlink()
    extra = ''
    if fm.get('argument-hint'):
        extra += f'Аргументы: `{fm["argument-hint"]}`\n\n'
    write_skill(name, fm.get('description', name), body, note + extra)
    # пути в остальных .md тоже чиним
    for md in dst.rglob('*.md'):
        if md.name == 'SKILL.md':
            continue
        t = md.read_text(encoding='utf-8')
        n = fix_body(t, name)
        if n != t:
            md.write_text(n, encoding='utf-8')
    return dst


def nav_lines(a, b):
    lines = NAV.read_text(encoding='utf-8').splitlines()
    return '\n'.join(lines[a - 1:b]).strip() + '\n'


if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)

# 1. Kalugin studio + исходные правила из навигатора рядом
NAV_PART = {  # строки разделов Части 2 навигатора
    'bot-01-brif': (372, 409), 'bot-02-scenariy': (410, 448), 'bot-03-arhitektura': (449, 481),
    'bot-04-sborka': (482, 513), 'bot-05-proverka': (514, 547), 'sayt-01-brif': (618, 651),
    'sayt-02-teksty': (652, 672), 'sayt-03-dizain': (673, 713), 'sayt-04-sborka': (714, 790),
    'sayt-05-proverka': (791, 839)}
for d in sorted((SRC_OF['kalugin-studio'] / 'skills').iterdir()):
    note = ('> Исходная версия этого этапа из навигатора лежит в [references/navigator.md](references/navigator.md). '
            'Правила из обоих файлов действуют вместе; при расхождении применяй более строгое.\n\n')
    dst = port_skill(d, note=note)
    (dst / 'references').mkdir(exist_ok=True)
    a, b = NAV_PART[d.name]
    (dst / 'references' / 'navigator.md').write_text(nav_lines(a, b), encoding='utf-8')

# Продажи и переписка из навигатора (блоки, которые раньше вёл Gemini)
prod = OUT / 'kalugin-prodazhi'
(prod / 'references').mkdir(parents=True)
for fn, (a, b) in {'bot-00-otkliki.md': (305, 338), 'bot-0-perepiska.md': (339, 371),
                   'sayt-00-otkliki.md': (549, 588), 'sayt-0-perepiska.md': (589, 617)}.items():
    (prod / 'references' / fn).write_text(nav_lines(a, b), encoding='utf-8')
write_skill('kalugin-prodazhi',
            'Продажи Николая: холодные заходы (ВК, Яндекс Карты, 2ГИС, email, Kwork), продолжение переписки, цены, дожимы. '
            'Используй, когда Николай присылает скриншот группы/карточки/ответа клиента или просит написать сообщение клиенту.',
            nav_lines(12, 182) + '\n---\n\n' + nav_lines(275, 289) +
            '\n---\n\n## Полные инструкции блоков продаж\n\n'
            '- Сайты, отклики и заходы (00): [references/sayt-00-otkliki.md](references/sayt-00-otkliki.md)\n'
            '- Сайты, переписка (0): [references/sayt-0-perepiska.md](references/sayt-0-perepiska.md)\n'
            '- Чат-боты, отклики и заходы (Б00): [references/bot-00-otkliki.md](references/bot-00-otkliki.md)\n'
            '- Чат-боты, переписка (Б0): [references/bot-0-perepiska.md](references/bot-0-perepiska.md)\n\n'
            'Когда клиент внёс предоплату, работа над проектом идёт по скиллам `sayt-01-brif`…`sayt-05-proverka` '
            'и `bot-01-brif`…`bot-05-proverka` (см. GEMINI.md).\n')

# 2–9. Остальные плагины: каждый skills/<x> -> .agents/skills/<x>
for p in ['kalugin-extra', 'unslop', 'impeccable', 'emil', 'ponytail', 'humanizer-ru',
          'frontend-design', 'web-quality-skills']:
    for d in sorted((SRC_OF[p] / 'skills').iterdir()):
        if d.is_dir():
            port_skill(d)

# Unslop: демо-примеры рядом со скиллом
shutil.copytree(SRC_OF['unslop'] / 'examples', OUT / 'unslop' / 'examples')
# Emil: шпаргалки из корня плагина
for f in ['ui-cheatsheet.md', 'performance-cheatsheet.md']:
    shutil.copy(SRC_OF['emil'] / f, OUT / 'emil-design-eng' / f)
with open(OUT / 'emil-design-eng' / 'SKILL.md', 'a', encoding='utf-8') as fh:
    fh.write('\n\n## Шпаргалки\n\n- [ui-cheatsheet.md](ui-cheatsheet.md)\n- [performance-cheatsheet.md](performance-cheatsheet.md)\n')
# Лицензии плагинов, у которых она лежит в корне
for p, sk in [('unslop', 'unslop'), ('emil', 'emil-design-eng'), ('ponytail', 'ponytail'),
              ('humanizer-ru', 'humanizer-ru'), ('web-quality-skills', 'web-quality-audit')]:
    if (SRC_OF[p] / 'LICENSE').exists() and not (OUT / sk / 'LICENSE').exists():
        shutil.copy(SRC_OF[p] / 'LICENSE', OUT / sk / 'LICENSE')

# Impeccable: подкоманды -> отдельные скиллы-обёртки
meta = json.loads((SRC_OF['impeccable'] / 'skills/impeccable/scripts/command-metadata.json').read_text())
for cmd, m in meta.items():
    if cmd == 'craft':  # устаревший алиас new-work
        continue
    ref = f'../impeccable/reference/{cmd}.md'
    native = (OUT / 'impeccable/reference' / f'{cmd}.native.md').exists()
    body = (f'# /impeccable-{cmd}\n\n'
            f'Подкоманда `{cmd}` скилла **impeccable**.\n\n'
            f'1. Прочитай [../impeccable/SKILL.md](../impeccable/SKILL.md) и выполни его раздел Setup '
            f'(запуск `.agents/skills/impeccable/scripts/impeccable context`).\n'
            f'2. Следуй плейбуку [{ref}]({ref})'
            + (f' (для iOS/Android: [../impeccable/reference/{cmd}.native.md](../impeccable/reference/{cmd}.native.md))' if native else '')
            + '.\n3. Перед любой правкой UI прочитай [../impeccable/reference/craft-floor.md](../impeccable/reference/craft-floor.md).\n\n'
            + (f'Аргументы: `{m["argumentHint"]}`\n\n' if m.get('argumentHint') else '')
            + f'Описание: {m["description"]}\n')
    write_skill(f'impeccable-{cmd}', m['description'], body)

# Impeccable: агенты -> скиллы
for a in sorted((SRC_OF['impeccable'] / 'agents').glob('*.md')):
    fm, body = split_fm(a.read_text(encoding='utf-8'))
    write_skill(a.stem, fm.get('description', a.stem),
                '> Бывший субагент Impeccable. В Antigravity выполняй его как отдельный шаг/агента; '
                'ограничения инструментов из оригинала: ' + (fm.get('disallowedTools') or 'нет') + '.\n\n' + body)

# Humanizer RU: commands -> скиллы
for c in sorted((SRC_OF['humanizer-ru'] / 'commands').glob('*.md')):
    fm, body = split_fm(c.read_text(encoding='utf-8'))
    body = body.replace('$ARGUMENTS', 'текст или путь к файлу, который прислал пользователь')
    body = ('Скилл-основа: [../humanizer-ru/SKILL.md](../humanizer-ru/SKILL.md).\n\n' + body)
    write_skill(f'humanizer-ru-{c.stem}', fm.get('description', c.stem), body)

# Проверки
bad = []
for sk in sorted(OUT.iterdir()):
    fm, body = split_fm((sk / 'SKILL.md').read_text(encoding='utf-8'))
    if fm.get('name') != sk.name or not fm.get('description'):
        bad.append(f'frontmatter {sk.name}')
    for md in sk.rglob('*.md'):
        for link in re.findall(r'\]\(([^)#\s]+)', md.read_text(encoding='utf-8')):
            if re.match(r'^[a-z]+:', link) or link.startswith('/'):
                continue
            if not (md.parent / link).exists():
                bad.append(f'broken link {md.relative_to(OUT)} -> {link}')
print('\n'.join(bad) or 'OK: frontmatter and relative links')

# Ponytail-help: убираем CLI Claude (band, /plugin, автоактивация через хуки)
ph = OUT / 'ponytail-help' / 'SKILL.md'
lines = ph.read_text(encoding='utf-8').splitlines()
keep, skip = [], False
for ln in lines:
    if ln.startswith('In Codex CLI and the IDE extension'):
        skip = True
    elif ln.startswith('## Deactivate'):
        skip = False
    elif ln.startswith('## Band (Claude Code)'):
        skip = True
        keep.append('## Default mode (Antigravity)\n\nУровень `full` включён постоянно через `GEMINI.md` '
                    '(раздел Ponytail). Сменить уровень на сессию: «ponytail lite» / «ponytail ultra».\n')
    elif ln.startswith('## More'):
        skip = False
    if not skip:
        keep.append(ln)
ph.write_text('\n'.join(keep) + '\n', encoding='utf-8')
print('ponytail-help cleaned')
