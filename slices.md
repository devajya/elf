# elf: slices

`elf` is a local, Christmas-themed workspace for Advent of Code (AoC).
You type `elf` in a terminal. A local server starts and opens a page in your default browser.
On that page you read the puzzle, write Python, run it, test it, submit the answer and sync the solution to GitHub.

## Architecture

```
terminal: elf / elf next / elf login
   │
CLI (Typer) ── starts ──> FastAPI server on localhost ── opens ──> default browser
                               │
                          adapters (one Protocol each, easy to replace):
                            PuzzleSource  -> AocdSource (aocd + request policy)
                            Runner        -> PythonRunner (subprocess + harness)
                            SolutionSync  -> GitSync (git commit + push)
                            Launcher      -> default browser (WSL aware)
                               │
disk: ~/advent-of-code-<year>/dayNN/solution.py  (git repo, solutions only)
      ~/advent-of-code-<year>/dayNN/tests.toml   (not in git: it has puzzle text)
      ~/advent-of-code-<year>/.elf/days.json     (not in git: the posted days)
      ~/.config/aocd/                            (aocd cache: token, inputs, prose, answers)
```

Front end: React, Vite, TypeScript and Monaco. The server serves the built files, so Node is not necessary at run time.

## Rules for requests to the AoC server

The AoC author asks automated tools to send few requests. `elf` obeys these rules:

1. `elf` never sends a request for a day before it unlocks (midnight, America/New_York).
   After a day unlocks, elf checks one time if AoC posted it (one public page request).
   If the day is not posted one hour after the unlock, the event is complete and elf stops checking forever.
2. `elf` gets each input one time only. aocd keeps it in its cache.
3. `elf` gets the puzzle page one time for each state: not solved, part 1 solved, both parts solved.
   The page is fetched again only after a correct submit, or when you click "Check AoC".
4. "Check AoC" for one day is possible a maximum of one time each 60 seconds.
5. `elf` sends one submit at a time. aocd does not send an answer that is certainly wrong (the same wrong value, or a value past a "too high" or "too low" limit).
   When the server says "wait", aocd waits for the time that the server gives.
6. `elf` never polls the server automatically.
7. aocd also limits the speed of all requests (a maximum of about 1 request each second).
8. `elf` never puts inputs or puzzle text in git.

## Slice 1: Command to window

**User story:** As a solver, I type `elf`, and a Christmas page opens in my default browser with a calendar of this year's days.

- Typer CLI `elf`. It starts uvicorn on localhost and opens the default browser. On WSL it opens the Windows browser.
- If `elf` is already active on the port, the command only opens the browser.
- `GET /api/calendar` gives each day and its state: locked, open or solved.
- Config file `~/.config/elf/config.toml` (optional): year, workspace, port, Python command.
- The number of days is not in the config. `EventDays` finds it (see rule 1), and the calendar grid grows with it.
- Test: unit tests for unlock times and config. API test for the calendar. A browser smoke test.

## Slice 2: Read the puzzle

**User story:** As a solver, I click a day, and I see the puzzle description and my personal input.

- `elf login` stores the AoC session cookie in the aocd token file.
- `PuzzleSource` Protocol. `AocdSource` uses the aocd cache first, and obeys the request rules.
- `GET /api/days/{day}` gives the puzzle articles (HTML) and the state of each part. `GET /api/days/{day}/input` gives the input.
- The front end cleans the HTML with DOMPurify before it shows it.
- Test: a `FakeSource` for all tests. Tests for the request rules (locked day, refresh limit).

## Slice 3: Write code

**User story:** As a solver, I write Python in the page, and my file is saved on my disk.

- Monaco editor with a Christmas theme. The theme is in one file, so it is easy to change.
- New days get a template with `part1(data)` and `part2(data)`.
- `GET` and `PUT /api/days/{day}/solution`. The page saves automatically, and also saves before each run.
- Test: API tests for read, write and template.

## Slice 4: Run on my input

**User story:** As a solver, I click Run, and I see my answer, my print output, any errors and the run time.

- `Runner` Protocol. `PythonRunner` starts `harness.py` in a subprocess.
- The harness calls `part1` or `part2`. It writes the answer to a separate file, so `print()` output never mixes with the answer.
- WebSocket `/api/run` streams stdout and stderr, then sends the result. A Stop button and a timeout stop the process.
- Test: runner tests for answer, print output, exception, timeout and stop.

## Slice 5: Test cases (optional)

**User story:** As a solver, I can add example inputs with expected answers, run them, and see which pass.

- `tests.toml` for each day. Git ignores it.
- A test panel to add, change and delete tests. "Run tests" runs all tests for the part.
- "Import examples" uses the aocd example parser on the cached puzzle text. It sends no request.
- Test: API tests for tests.toml. Runner tests for pass and fail.

## Slice 6: Submit and sync

**User story:** As a solver, I submit my answer from the page, and when it is correct, my solution goes to GitHub automatically.

- `POST /api/days/{day}/submit` sends the answer through aocd and gives the result: correct, wrong, blocked or error.
- `SolutionSync` Protocol. `GitSync` commits the solution file only. It pushes if the workspace has a remote.
- "Check AoC" is for answers that you submitted on the AoC site. It reads the puzzle page one time and finds your solved parts.
- Stars show on the calendar.
- Test: git tests in a temporary repo with a local bare remote. Submit tests with a fake source.

## Slice 7: Part 2 flow

**User story:** As a solver, when part 1 is correct, part 2 appears on the same page with no extra steps.

- After a correct part 1, the server gets the puzzle page one time. The page then shows part 2 and selects it.
- `elf next` opens the page at the first part that is not solved on the latest open day.
- `elf` with no arguments opens today's day. `elf day N` opens day N.
- Test: flow test from part 1 submit to part 2 with a fake source. CLI tests for `next`.

## Backlog

- C++ runner (compile with `g++`, then run).
- Python language server in Monaco.
- Terminal in the page (xterm.js).
- Countdown to the next unlock.
