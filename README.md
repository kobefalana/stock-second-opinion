# Stock second opinion

A free skill for Claude. It reads a US company's own reports and answers three questions: what could a share be worth, what must be true at today's price, and where could this be wrong?

Made by [My AI Reads Markets](https://x.com/AIReadsMarkets).

## Install

**Claude app or claude.ai:** download [stock-second-opinion.zip](https://github.com/kobefalana/stock-second-opinion/releases/latest/download/stock-second-opinion.zip). In Claude, turn on code execution, open your skills list, choose to upload a skill and pick the zip. Anthropic's guide: https://support.claude.com/en/articles/12512180-use-skills-in-claude

**Claude Code:** unzip it into `~/.claude/skills/`.

## Use

Attach the newest 10-K and 10-Q as PDFs (free at sec.gov) and ask:

> What is Micron worth? The price is $___ today.

Without files, Claude looks for the reports itself if it has web access.

## What to expect

- Two runs can give two values. In four test runs with an early version, the base value for Micron was $479 and $503, and for Netflix $56 and $59. Compare the assumptions, not only the number.
- The values will not match the full reports by My AI Reads Markets, which take more time and use more sources.
- Not for banks, insurers, funds, crypto, or companies without sales.
- The skill has two small Python scripts, one for the math and one to check quotes. They need no account and send nothing anywhere. Reading PDFs may need the free package `pypdf`. Read them before you install, as with any skill.

Research, not investment advice. Not made or endorsed by Anthropic.

Free to use, change and share under the [MIT License](LICENSE).
