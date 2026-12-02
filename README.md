# elf 🎄

Slop cannon, but a festive interface for [Advent of Code](https://adventofcode.com) (AoC).

Type `elf` in a terminal. A local server starts and opens a page in your default browser. On that page you can:

- Read the puzzle and your personal input.
- Write Python in a Monaco editor. The file is saved in your solutions folder.
- Run your code on your input, or on your own test cases.
- Submit the answer. When it is correct, elf commits the solution and pushes it to GitHub.
- Solve part 2 on the same page. It opens automatically after a correct part 1.

All code runs on your machine.

## Install

You need Python 3.11+, [uv](https://docs.astral.sh/uv/), Node 20+ and git.

```sh
cd web && npm ci && npm run build && cd ..
uv tool install .
```

Then store your AoC session cookie:

1. Log in to adventofcode.com in your browser.
2. Open the developer tools and copy the value of the `session` cookie.
3. Run `elf login` and paste the value.

## Commands

| Command | What it does |
|---|---|
| `elf` | Start elf and open today's day. |
| `elf next` | Open the first part that is not solved on the latest open day. |
| `elf day 5` | Open day 5. |
| `elf login` | Store your AoC session cookie. |
| `elf demo` | Try elf with an offline demo puzzle. It uses its own folder and port, and never pushes. |

If elf is already active, these commands only open the browser.
Add `--no-open` to start the server without the browser.

On the day page, `Ctrl+'` runs the code, `Ctrl+Enter` submits the answer, and `Ctrl+S` saves the file.

## Solutions folder and GitHub sync

elf writes each day to `~/advent-of-code-<year>/dayNN/solution.py`. A solution has two functions:

```python
def part1(data: str):
    ...

def part2(data: str):
    ...
```

`data` is your input without the trailing newline. Return the answer. `print()` output goes to the output panel and does not change the answer.

The workspace is a git repository. elf makes it the first time it starts. To push to GitHub, add a remote one time:

```sh
cd ~/advent-of-code-2026
gh repo create advent-of-code-2026 --public --source . --remote origin
```

Without a remote, elf only commits.

> **Warning:** Do not commit inputs or puzzle text. The AoC author asks people not to share them. The workspace `.gitignore` keeps `input.txt` and `tests.toml` out of git.

## Config

The config file is `~/.config/elf/config.toml`. You do not need it. All keys are optional.

```toml
year = 2026                 # default: this year in December, else last year
workspace = "~/advent-of-code-2026"
port = 8125
python = "python3"          # the Python that runs your solutions
timeout = 60.0              # seconds before a run stops
```

## Requests to AoC

elf uses [aocd](https://github.com/wimglenn/advent-of-code-data) for all traffic to adventofcode.com. elf obeys these rules:

- No request for a day before it unlocks.
- After a day unlocks, one public request checks if AoC posted it. If a day is not posted one hour after its unlock, the event is complete and elf stops checking. So the number of days is not in the config.
- The User-Agent header names elf (`github.com/devajya/elf`), as AoC asks.
- Each input is fetched one time. aocd keeps it in `~/.config/aocd`.
- The puzzle page is fetched one time for each state (not solved, part 1 solved, both solved).
- "Check AoC" (for answers that you submitted on the site) is possible one time each 60 seconds for each day.
- One submit at a time. aocd does not send an answer that is certainly wrong.
- No automatic polling.

## Development

```sh
uv sync                                     # Python dependencies
uv run pytest                               # backend tests
cd web && npm test                          # front end unit tests
cd web && npm run build && npx playwright test   # browser tests (offline demo puzzle)
```

For front end work, start the backend with `ELF_DEV_ORIGIN=localhost:5173 uv run elf --no-open`, then run `npm run dev` in `web/`.

`ELF_DEMO=1` uses an offline demo puzzle instead of AoC. The browser tests use it.

## Credits

- [Advent of Code](https://adventofcode.com) by Eric Wastl: the puzzles.
- [advent-of-code-data (aocd)](https://github.com/wimglenn/advent-of-code-data) and [aocd-example-parser](https://github.com/wimglenn/aocd-example-parser) by wimglenn: all requests to AoC, and the example data.
- [FastAPI](https://github.com/fastapi/fastapi), [Uvicorn](https://github.com/encode/uvicorn) and [Typer](https://github.com/fastapi/typer): the server and the CLI.
- [tomli-w](https://github.com/hukkin/tomli-w): writes the test case files.
- [Monaco Editor](https://github.com/microsoft/monaco-editor): the code editor.
- [React](https://github.com/facebook/react), [Vite](https://github.com/vitejs/vite) and [DOMPurify](https://github.com/cure53/DOMPurify): the front end and the safe puzzle HTML.
- [uv](https://github.com/astral-sh/uv), [pytest](https://github.com/pytest-dev/pytest), [Vitest](https://github.com/vitest-dev/vitest) and [Playwright](https://github.com/microsoft/playwright): the tooling and the tests.
