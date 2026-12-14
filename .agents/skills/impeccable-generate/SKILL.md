---
name: impeccable-generate
description: "Agent-driven live variant generation. Boots live mode, finds the named element on the open page, scrolls the browser to it, and delivers N variants in the requested direction for the user to cycle and accept."
---

# /impeccable-generate

Подкоманда `generate` скилла **impeccable**.

1. Прочитай [../impeccable/SKILL.md](../impeccable/SKILL.md) и выполни его раздел Setup (запуск `.agents/skills/impeccable/scripts/impeccable context`).
2. Следуй плейбуку [../impeccable/reference/generate.md](../impeccable/reference/generate.md).
3. Перед любой правкой UI прочитай [../impeccable/reference/craft-floor.md](../impeccable/reference/craft-floor.md).

Аргументы: `[count] [direction] variants of [element]`

Описание: Agent-driven live variant generation. Boots live mode, finds the named element on the open page, scrolls the browser to it, and delivers N variants in the requested direction for the user to cycle and accept. Use for requests that name an element and a direction, like 'generate 3 bold variants of the pricing cards', skipping manual element picking.
