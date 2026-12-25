![Backroom Crew](docs/banner-en.png)

[中文说明](README.zh-CN.md) | [Download](https://github.com/xwysam/backroom-crew/releases/latest) | [Try it for free](docs/free-ai.md) | [What is new](CHANGELOG.md) | [Report a problem](https://github.com/xwysam/backroom-crew/issues)

# Backroom Crew

### A multi-agent AI workforce for your own PC. One instruction in, finished work out.

Backroom Crew turns a single sentence into coordinated action. A lead agent works out the plan, divides the job, and puts up to three specialists to work **in parallel**. They research the web, produce and edit files, run programs and, with your permission, operate the mouse and keyboard. The lead then reviews every part and delivers one result.

It is orchestration you can actually see. No terminal, no scripts, no wall of logs: a live command desk shows who is working, what they are doing this second, and when a decision needs you.

**You run the shop. Your AI crew runs the back room.**

![The crew at work](docs/desk-en.png)

## Built on four ideas

| | |
|---|---|
| **Orchestration** | One lead, up to three teammates, working side by side. Each has its own memory and mission. The lead plans, delegates, reviews and combines. |
| **Real action** | Not just answers. The crew searches, writes, edits, organises and runs things on your Windows PC. |
| **Human command** | Commands the engine flags as risky stop for your decision, for the lead and for every teammate. Redirect the work at any moment, or halt the whole crew with one button. |
| **Radical clarity** | Every step in plain language, live, in nine languages. Made for people who have never opened a terminal. |

## What the crew can do

**A back room you can watch**
- The lead sits at the big screen and every crew member has a small one, with a character of its own, all on one page. The words being written, the command being run and the page being searched show up as they happen.
- Who is napping, who is typing, who has a hand up for your OK and who is done: one look tells you.
- You only talk to the lead, who runs the crew. Click any small screen to read every step that member took, what was asked and what came back.

**Multi-agent teamwork**
- The lead splits a job into parts and runs up to three teammates side by side, each with its own memory and its own task.
- The lead waits for everyone, checks the parts and puts the result together.

**It explains itself**
- On the first start the lead shows you around the desk, one thing at a time.
- The guide says how everything works and what it can and cannot do. Examples go into the message box with one click, and abilities can be turned off.

![The guide](docs/guide-en.png)

**One head, many hands**
- The lead does the thinking: it splits a job into steps and draws them as a flow chart, one after the other, side by side or both. Small jobs it simply does itself.
- **Nothing goes on unchecked.** Each member first checks its own work against the goal. Then the app looks at the files, and an AI that did not do the work looks at the result. Only then does the next step start.
- Poor work goes back with a reason, at most twice. If it still fails, the lead gets a report and may try one other way, but it can never lower the goal. After that you decide: try again, change the goal, or accept it.
- At the end the whole job is checked against what you asked for. A check that could not run never counts as passed.
- The chart is yours to change: drag steps, pull lines, hand them over, add your own, or draw a whole chart yourself.
- Loops: a review can send the work back to an earlier step until it is right, with a limit on the rounds.
- Every member has a memory of its own, made of short notes you can read, add to and delete.
- A progress bar shows how many steps are done. At the end the lead puts all results together and answers you in the chat.

![A plan as a flow chart](docs/plan-en.png)

**The right AI for each job**
- The lead judges how hard each part is. Easy ones go to a light model with little thinking, hard ones to a strong model that thinks longer. That saves your limit for the work that needs it.
- Works with the models of every company you connect, not only one. Choose the model and the thinking time for each level yourself if you like, or give a crew member a fixed AI.
- One page shows what is left of each plan or balance, when it is full again, and what was used here.

![AIs and limits](docs/ais-en.png)

**A task board that runs itself**
- Drop a task on the board, or let the lead do it from the chat. Named crew members pick up the cards and work through them.
- Build your own crew: give each member a name, a specialty and, if you like, its own AI.
- No name on a card? The best fit is chosen from what each member is good at, and the card says why.
- Drag a card onto a crew member to hand it over, or up and down to change what comes first, at any time while it waits.
- Chain cards, so the next one starts with the result of the one before. Send a card back with a note when you want it different.

![The task board](docs/board-en.png)

**Get things done on your computer**
- **Web:** search, read pages, collect sources.
- **Files:** create, edit, find and tidy files in the work folder.
- **Pictures, documents, recordings and videos:** press the paper clip, drag a file in or paste a screenshot. This works with every AI you connect, because the files are prepared on your PC first: an AI that can see gets the picture, any other gets the words on it, or help from another AI you connected. A video becomes still pictures plus what is said.
- **Make pictures:** describe one and get it in the chat and in your work folder. Works with ChatGPT, OpenAI, OpenRouter and Grok. Off until you switch it on, because every picture uses up your plan or credit.
- **Commands:** run programs and scripts on Windows.
- **Mouse and keyboard (experimental):** look at your windows, click and type in ordinary programs. You watch the window it works in and its pointer on the big screen. Off until you switch it on, and it asks first.

**Pick your own skills**
- A skill is a set of instructions for one kind of work, such as Word and Excel files, PDFs or posters. Switch on what you need; the crew picks the right one for each job.
- Skills made by other people work too, in the common `SKILL.md` format of Claude Code, Codex and Hermes. Search for one, paste a GitHub address, or take over skills that other assistants already have on your computer.
- Every skill is scanned and shown to you before it is added. One that looks dangerous is refused. A scan does not catch everything, so add only skills whose author you trust.

**Stay under your control**
- Commands the engine considers risky stop and wait for your yes or no. This also applies to teammates.
- Talk to the lead while it works, change your mind, or stop the whole crew with one button.
- See how many tokens each chat has used, teammates included.
- Long chats are summarised automatically, and you can read the summary.

**On your phone, too (new)**
- Press Phone on the computer, turn it on and scan the code once. After that, the icon on your home screen is enough to give tasks, say yes or no and open files.
- Off until you turn it on. Logins, keys and settings can only be changed on the computer, and every phone can be removed.
- The phone must be on the same Wi-Fi; from elsewhere you need Tailscale. The connection on your Wi-Fi is not encrypted, so use it only on a network you trust.

**Speak your language**
- English, 简体中文, 繁體中文, 日本語, 한국어, Español, Français, Deutsch, Português. The app starts in the language of your computer. Apart from English and Chinese, the texts have not been checked by native speakers yet; corrections are welcome in `lang/`.

## Try asking

- "Plan a weekend food stall: what sells well, a shopping list for 80 portions, and a price list."
- "Compare these three printers, one teammate per printer, and write me a one-page recommendation."
- "Sort the files in my work folder by project and show me the plan before you move anything."

## How it works

```
you ──► lead ──┬──► teammate 1 ──► web, files, commands
        ▲      ├──► teammate 2 ──► web, files, commands
        │      └──► teammate 3 ──► web, files, commands
        └── checks, combines, reports back to you
```

The desk is a small Python program that listens only on your own computer. The engine underneath is [Hermes Agent](https://github.com/NousResearch/hermes-agent).

## Install

1. Download `BackroomCrew-Setup.exe` from the [latest release](https://github.com/xwysam/backroom-crew/releases/latest).
2. Double-click it and press Install. It takes a few minutes and about 2.5 GB. No administrator password is needed.
3. The app opens by itself and guides you through the rest.

**Windows will probably warn you about an "unknown publisher".** The file is not code-signed yet. Compare its SHA-256 with `SHA256SUMS.txt` in the release, or build it yourself from this source.

Needs 64-bit Windows 10 or 11, 6 GB of free disk space and an internet connection.

## Your first five minutes

1. **Language.** Already set to the language of your computer. Change it if you like.
2. **AI.** Sign in with your ChatGPT plan, or pick another company and paste its API key. The page links to the place where you make one.
3. **Live test.** The app sends one short message, so you know the connection works before you start.
4. **Your lead.** Pick a helper, a writer, a researcher or an organizer, and give it a name. You can switch on mouse and keyboard control here.
5. **First job.** Type what you want in one sentence and press Enter.

While it works, the bar at the top always tells you what is going on:

| Colour | Meaning |
|---|---|
| Dark | Free, waiting for a job |
| Dark teal | Working. The line below shows how long and how many steps |
| Yellow | It needs your yes or no |
| Orange | It may be stuck, or something went wrong |
| Green | Done |

Finished files are in `Documents\Backroom Crew`. Next time, double-click **Backroom Crew** on the desktop. To update, run the newest installer: your chats and settings stay.

## Which AI can I use?

| | How to connect | Who charges you |
|---|---|---|
| ChatGPT | Sign in on OpenAI's own page | Counts toward your ChatGPT plan |
| Claude, OpenAI API, Gemini, DeepSeek, Kimi, GLM, Qwen, Grok, OpenRouter | Paste an API key | That company, usually by use |
| Any other service that is "OpenAI compatible", or a model on your own computer (Ollama, LM Studio) | Enter its address and key | That service; your own model costs nothing |

New to API keys? The app walks you through it step by step: which page to open, which button to press, how to pay, and what to do when it does not work.

**A plan and an API key are paid separately.** A ChatGPT plan works here by signing in. A Claude plan does not: Anthropic does not allow other apps to offer that sign-in, so Claude needs an API key with its own credit. Some companies, such as Google with Gemini, usually give a free allowance on their keys.

The ChatGPT sign-in is the one built into Hermes. OpenAI now has a newer sign-in for open-source apps, and Backroom Crew will move to it when Hermes supports it. Until then the sign-in could stop working; an API key is the fallback.

The AI itself runs at the company you choose. Only the app, your files and your chats are on your computer.

## Privacy and safety

- What you type, and the parts of files the helper reads, are sent to the AI company you picked. This project has no server and collects nothing.
- Your key is stored in plain text in `%LOCALAPPDATA%\BackroomCrew\home\.env`. Anyone who can use your Windows account can read it.
- Pictures, scans, recordings and videos are prepared on your computer. The listening program ([whisper.cpp](https://github.com/ggml-org/whisper.cpp), about 200 MB) is downloaded only when you press Install; the sound itself is never sent. The pictures and the text your AI looks at do go to its company.
- The desk listens only on your own computer (`127.0.0.1`). Only after you turn on Phone can a phone on the same network that has scanned the code come in.
- The helper is told to work in `Documents\Backroom Crew`. **This is an instruction, not a wall.** It can run commands with your Windows account. Commands the engine considers risky wait for your OK, but no filter catches everything. Do not give it access to anything you cannot afford to lose, and keep backups.

## Questions

**Is it free?** The app is free and open source. The AI is not ours: you pay the company you connect, through your plan or your key.

**Does the AI run on my computer?** No. The crew, your files and your chats are on your computer. The thinking happens at the AI company you choose.

**Do I need to know how to code?** No. You type what you want and answer yes or no.

**What if a teammate does something wrong?** Press Stop. Finished files stay, so keep a backup of anything important before you hand it over.

**Can I use my own Hermes?** If Hermes is already installed for your Windows account, Backroom Crew uses that engine, with its own separate settings and chats.

**Can I close the window?** Yes. The crew keeps working next to the clock. To stop everything, right-click the icon there and choose Quit.

## Where it is going

Plans, not promises:

- Scheduled jobs.
- A signed installer.

Have an idea? [Open an issue](https://github.com/xwysam/backroom-crew/issues).

## Good to know

This is version 0.3, an early release.

- Teammates make big jobs faster, but they use more tokens. Small jobs stay with the lead.
- Up to three teammates per job, and up to three cards at once on the board (two unless you change it). They do not talk to each other.
- Letting the app choose who does a card uses a few tokens. Pick someone yourself to save them.
- Mouse and keyboard control uses Hermes's own driver, [cua-driver](https://github.com/trycua/cua), which is downloaded only when you switch it on. It is experimental, so please report what you see. Watch it while it works, and do not use it for banking, passwords or anything you cannot undo.
- A video is seen as at most 54 still pictures, so quick movements can be missed. Speech written down from a recording can have wrong names and numbers. Scans and pictures are read by Windows itself, in the languages installed there.
- Windows only. No scheduled tasks yet.

## Remove it

Close the app, then delete `%LOCALAPPDATA%\BackroomCrew` and the shortcuts on the desktop and in the Start menu. Your files stay in `Documents\Backroom Crew`.

## Build it yourself

```
pip install pillow
python installer/build.py
```

The result is `dist/BackroomCrew-Setup.exe`. To run from source, use `start.cmd`. Tests: `python tests/crew.py` runs a whole crew with a stand-in AI at no cost, `tests/launch.ps1` opens the finished installer and installs it in a folder of its own, `python tests/guide.py` walks through the first start and the guide, `python tests/draw.py` draws a chart with the mouse, `python tests/plans.py` takes a plan from the first step to the summary, `python tests/addai.py` adds, uses and removes a second AI, `python tests/levels.py` checks which models count as light or strong for each company, `python tests/languages.py` checks every page in every language, `tests/window.ps1` draws the installer window in every language, and `python tests/newuser.py` goes through setup like a new user (these need Playwright and Chrome; the last one also an installed engine).

## What is in this repository

| | |
|---|---|
| `panel.py`, `panel.html` | The desk: live steps, teammates, approvals |
| `setup.py`, `setup.html` | The first-run guide |
| `gateway.py` | Starts and stops the engine |
| `chats.py` | Chats, summaries and usage |
| `plan.py`, `proof.py` | Flow charts, and the checks of every step and of the whole job |
| `phone.py`, `qr.py`, `pair.html` | The door for your phone |
| `board.py`, `board.html` | The task board and your crew |
| `agents/` | What each kind of lead is told |
| `lang/` | All texts, one file per language |
| `media.py`, `media.ps1` | Prepares pictures, documents, recordings and videos for every AI |
| `plugins/kit-files/` | Small engine plugin: opens such files for the AI |
| `plugins/kit-meter/` | Small engine plugin: usage, summaries, teammates |
| `installer/` | The Windows installer |
| `tests/` | Tests and README pictures |

Want to help? See [CONTRIBUTING.md](CONTRIBUTING.md). Found a security problem? See [SECURITY.md](SECURITY.md).

## Built on

[Hermes Agent](https://github.com/NousResearch/hermes-agent) by Nous Research is the engine. Backroom Crew is an independent project and is not made or endorsed by Nous Research or any AI company. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

[MIT licence](LICENSE).
