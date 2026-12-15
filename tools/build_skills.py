#!/usr/bin/env python3
"""Собирает базу для Google Antigravity из установленных плагинов Claude.

- plugins/<плагин>/      — полная побайтная копия исходного плагина (все файлы, кроме .git).
- .agents/skills/<имя>/  — скиллы первого уровня: оригинальные тексты и шапки целиком;
                           меняются только пути, чтобы ссылки работали в плоской структуре.
"""
import json, re, shutil, sys
from pathlib import Path

S = Path(sys.argv[1])           # каталог synced-плагинов
REPO = Path(sys.argv[2])        # корень репозитория
NAV = Path(sys.argv[3])         # навигатор
OUT = REPO / '.agents/skills'
MIRROR = REPO / 'plugins'
FD = '2ca4e30e-2482-4c94-8644-6c26adf27391'  # frontend-design

JUNK = {'.git', '.in_use'}      # .git — история чужого репо, .in_use — служебный lock Claude
PLUGINS = ['kalugin-studio', 'kalugin-extra', 'unslop', 'impeccable', 'emil', 'ponytail',
           'humanizer-ru', 'frontend-design', 'web-quality-skills']
def src(p):
    """Папка плагина; после обновления Claude кладёт новую версию как <имя>~gN — берём самую свежую."""
    base = FD if p == 'frontend-design' else p
    found = sorted((x for x in S.glob(base + '~g*') if x.is_dir()), key=lambda x: int(x.name.rsplit('~g', 1)[1]))
    return found[-1] if found else S / base


SRC_OF = {p: src(p) for p in PLUGINS}
NAME_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
NAV_LINES = NAV.read_text(encoding='utf-8').splitlines()


def ignore(_d, names):
    return [n for n in names if n in JUNK]


def split_raw(text):
    """(сырой текст шапки без ---, тело)."""
    m = re.match(r'^---\n(.*?)\n---\n?', text, re.S)
    return (m.group(1), text[m.end():]) if m else ('', text)


def with_name(raw_fm, name):
    """Оригинальная шапка; строка name добавляется, только если её не было."""
    if re.search(r'^name:', raw_fm, re.M):
        assert re.search(rf'^name:\s*["\']?{re.escape(name)}["\']?\s*$', raw_fm, re.M), name
        return raw_fm
    return f'name: {name}\n{raw_fm}'


# Ссылки вида /plugin:skill -> /skill (в Antigravity скиллы плоские)
PLUG_RE = re.compile(r'(?<![\w.])(?:kalugin-studio|kalugin-extra|unslop|impeccable|emil|ponytail|humanizer-ru|frontend-design|web-quality-skills):([a-z0-9-]+)')
REF_RE = re.compile(r'/impeccable:impeccable\s+(critique|audit|polish|shape|init|document|extract|bolder|quieter|distill|'
                    r'harden|onboard|animate|colorize|typeset|layout|delight|overdrive|clarify|adapt|optimize|live|generate)\b')


def fix_paths(body, skill):
    """Только механика путей: имена команд и расположение папки скилла."""
    body = REF_RE.sub(r'/impeccable-\1', body)
    body = PLUG_RE.sub(r'\1', body)
    body = body.replace('${CLAUDE_SKILL_DIR}', f'.agents/skills/{skill}')
    body = body.replace('${CLAUDE_PLUGIN_ROOT}/skills/impeccable', '.agents/skills/impeccable')
    body = body.replace('<skill-base-dir>', '.agents/skills/impeccable')
    body = body.replace('](../skills/impeccable/', '](../impeccable/')
    return body


def write_skill(name, raw_fm, body, prefix=''):
    assert NAME_RE.match(name), name
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    (d / 'SKILL.md').write_text(f'---\n{with_name(raw_fm, name)}\n---\n{prefix}{fix_paths(body, name)}', encoding='utf-8')


def port_file(src, name, prefix=''):
    raw, body = split_raw(src.read_text(encoding='utf-8'))
    write_skill(name, raw, body, prefix)


def port_skill(src_dir, name=None, prefix=''):
    """Копирует папку скилла целиком; SKILL.md — оригинал, правятся только пути."""
    name = name or src_dir.name
    dst = OUT / name
    if dst.exists():
        raise SystemExit(f'duplicate skill {name}')
    shutil.copytree(src_dir, dst, ignore=ignore)
    port_file(src_dir / 'SKILL.md', name, prefix)
    for md in dst.rglob('*.md'):
        if md.name == 'SKILL.md':
            continue
        t = md.read_text(encoding='utf-8')
        n = fix_paths(t, name)
        if n != t:
            md.write_text(n, encoding='utf-8')
    return dst


def nav(a, b=None):
    return '\n'.join(NAV_LINES[a - 1:(b or len(NAV_LINES))]).rstrip() + '\n'


for d in (OUT, MIRROR):
    if d.exists():
        shutil.rmtree(d)
OUT.mkdir(parents=True)

# 0. Полные копии плагинов (README, CHANGELOG, иконки, манифесты, hooks, tests, eval, docs…)
for p in PLUGINS:
    shutil.copytree(SRC_OF[p], MIRROR / p, ignore=ignore)

# 1. Kalugin studio + исходные правила из навигатора рядом
NAV_PART = {  # строки разделов Части 2 навигатора; None = до конца файла
    'bot-01-brif': (372, 409), 'bot-02-scenariy': (410, 448), 'bot-03-arhitektura': (449, 481),
    'bot-04-sborka': (482, 513), 'bot-05-proverka': (514, 547), 'sayt-01-brif': (618, 651),
    'sayt-02-teksty': (652, 672), 'sayt-03-dizain': (673, 713), 'sayt-04-sborka': (714, 790),
    'sayt-05-proverka': (791, None)}
for d in sorted((SRC_OF['kalugin-studio'] / 'skills').iterdir()):
    note = ('\n> Исходная версия этого этапа из навигатора лежит в [references/navigator.md](references/navigator.md). '
            'Правила из обоих файлов действуют вместе; при расхождении применяй более строгое.\n')
    dst = port_skill(d, prefix=note)
    (dst / 'references').mkdir(exist_ok=True)
    (dst / 'references' / 'navigator.md').write_text(nav(*NAV_PART[d.name]), encoding='utf-8')

# Продажи и переписка из навигатора (Часть 1 целиком + блоки 00, 0, Б00, Б0) — дословно
prod = OUT / 'kalugin-prodazhi'
(prod / 'references').mkdir(parents=True)
for fn, (a, b) in {'bot-00-otkliki.md': (305, 338), 'bot-0-perepiska.md': (339, 371),
                   'sayt-00-otkliki.md': (549, 588), 'sayt-0-perepiska.md': (589, 617),
                   'navigator-chast-1-polnostyu.md': (1, 304)}.items():
    (prod / 'references' / fn).write_text(nav(a, b), encoding='utf-8')
shutil.copy(NAV, prod / 'references' / 'navigator-original.md')
write_skill('kalugin-prodazhi',
            'description: "Продажи Николая: холодные заходы (ВК, Яндекс Карты, 2ГИС, email, Kwork), продолжение переписки, '
            'цены, дожимы. Используй, когда Николай присылает скриншот группы/карточки/ответа клиента или просит написать '
            'сообщение клиенту."',
            '\n' + nav(12, 182) + '\n---\n\n' + nav(275, 297) +
            '\n---\n\n## Полные инструкции блоков продаж\n\n'
            '- Сайты, отклики и заходы (00): [references/sayt-00-otkliki.md](references/sayt-00-otkliki.md)\n'
            '- Сайты, переписка (0): [references/sayt-0-perepiska.md](references/sayt-0-perepiska.md)\n'
            '- Чат-боты, отклики и заходы (Б00): [references/bot-00-otkliki.md](references/bot-00-otkliki.md)\n'
            '- Чат-боты, переписка (Б0): [references/bot-0-perepiska.md](references/bot-0-perepiska.md)\n'
            '- Часть 1 навигатора целиком: [references/navigator-chast-1-polnostyu.md](references/navigator-chast-1-polnostyu.md)\n'
            '- Навигатор целиком: [references/navigator-original.md](references/navigator-original.md)\n')

# 2–9. Остальные плагины: каждый skills/<x> -> .agents/skills/<x>
for p in ['kalugin-extra', 'unslop', 'impeccable', 'emil', 'ponytail', 'humanizer-ru',
          'frontend-design', 'web-quality-skills']:
    for d in sorted((SRC_OF[p] / 'skills').iterdir()):
        if d.is_dir():
            port_skill(d)

# Вспомогательные материалы рядом со скиллами (полные копии лежат и в plugins/)
shutil.copytree(SRC_OF['unslop'] / 'examples', OUT / 'unslop' / 'examples')
shutil.copytree(SRC_OF['ponytail'] / 'examples', OUT / 'ponytail' / 'examples')
for f in ['ui-cheatsheet.md', 'performance-cheatsheet.md']:
    shutil.copy(SRC_OF['emil'] / f, OUT / 'emil-design-eng' / f)
with open(OUT / 'emil-design-eng' / 'SKILL.md', 'a', encoding='utf-8') as fh:
    fh.write('\n\n## Шпаргалки\n\n- [ui-cheatsheet.md](ui-cheatsheet.md)\n- [performance-cheatsheet.md](performance-cheatsheet.md)\n')
with open(OUT / 'ponytail' / 'SKILL.md', 'a', encoding='utf-8') as fh:
    fh.write('\n\n## Examples\n\nРазборы «плохо/хорошо»: [examples/README.md](examples/README.md)\n')
for p, sk in [('unslop', 'unslop'), ('emil', 'emil-design-eng'), ('ponytail', 'ponytail'),
              ('humanizer-ru', 'humanizer-ru'), ('web-quality-skills', 'web-quality-audit')]:
    if not (OUT / sk / 'LICENSE').exists():
        shutil.copy(SRC_OF[p] / 'LICENSE', OUT / sk / 'LICENSE')

# Impeccable: подкоманды -> скиллы-обёртки (текст подкоманды целиком в reference/<cmd>.md)
meta = json.loads((SRC_OF['impeccable'] / 'skills/impeccable/scripts/command-metadata.json').read_text())
for cmd, m in meta.items():
    if cmd == 'craft':  # устаревший алиас new-work, его reference/craft.md лежит в impeccable/
        continue
    ref = f'../impeccable/reference/{cmd}.md'
    native = (OUT / 'impeccable/reference' / f'{cmd}.native.md').exists()
    body = (f'\n# /impeccable-{cmd}\n\n'
            f'Подкоманда `{cmd}` скилла **impeccable**.\n\n'
            f'1. Прочитай [../impeccable/SKILL.md](../impeccable/SKILL.md) и выполни его раздел Setup '
            f'(запуск `.agents/skills/impeccable/scripts/impeccable context`).\n'
            f'2. Следуй плейбуку [{ref}]({ref})'
            + (f' (для iOS/Android: [../impeccable/reference/{cmd}.native.md](../impeccable/reference/{cmd}.native.md))' if native else '')
            + '.\n3. Перед любой правкой UI прочитай [../impeccable/reference/craft-floor.md](../impeccable/reference/craft-floor.md).\n')
    fm = f'description: {json.dumps(m["description"], ensure_ascii=False)}'
    if m.get('argumentHint'):
        fm += f'\nargument-hint: {json.dumps(m["argumentHint"], ensure_ascii=False)}'
    write_skill(f'impeccable-{cmd}', fm, body)

# Impeccable: агенты -> скиллы (шапка и текст оригинала)
for a in sorted((SRC_OF['impeccable'] / 'agents').glob('*.md')):
    port_file(a, a.stem)

# Humanizer RU: commands -> скиллы (шапка и текст оригинала; добавлена только строка name)
for c in sorted((SRC_OF['humanizer-ru'] / 'commands').glob('*.md')):
    port_file(c, f'humanizer-ru-{c.stem}',
              prefix='\nСкилл-основа: [../humanizer-ru/SKILL.md](../humanizer-ru/SKILL.md). '
                     '`$ARGUMENTS` = текст или путь к файлу, который прислал пользователь.\n')

# Проверки: шапка и относительные ссылки
bad = []
for sk in sorted(OUT.iterdir()):
    raw, _ = split_raw((sk / 'SKILL.md').read_text(encoding='utf-8'))
    if not re.search(rf'^name:\s*["\']?{sk.name}["\']?\s*$', raw, re.M) or not re.search(r'^description:', raw, re.M):
        bad.append(f'frontmatter {sk.name}')
    for md in sk.rglob('*.md'):
        for link in re.findall(r'\]\(([^)#\s]+)', md.read_text(encoding='utf-8')):
            if re.match(r'^[a-z]+:', link) or link.startswith('/'):
                continue
            if not (md.parent / link).exists():
                bad.append(f'broken link {md.relative_to(OUT)} -> {link}')
print('\n'.join(bad) or 'OK: frontmatter and relative links')
