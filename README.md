![Backroom Crew](docs/banner-en.png)

[中文说明](README.zh-CN.md) | [Download](https://github.com/xwysam/backroom-crew/releases/latest) | [What is new](CHANGELOG.md) | [Report a problem](https://github.com/xwysam/backroom-crew/issues)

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

**Multi-agent teamwork**
- The lead splits a job into parts and runs up to three teammates side by side, each with its own memory and its own task.
- Every teammate has a card: its task, what it is doing now, and what it handed in.
- The lead waits for everyone, checks the parts and puts the result together.

**Get things done on your computer**
- **Web:** search, read pages, collect sources.
- **Files:** create, edit, find and tidy files in the work folder.
- **Commands:** run programs and scripts on Windows.
- **Mouse and keyboard (experimental):** look at your windows, click and type in ordinary programs. Off until you switch it on, and it asks first.

**Stay under your control**
- Commands the engine considers risky stop and wait for your yes or no. This also applies to teammates.
- Talk to the lead while it works, change your mind, or stop the whole crew with one button.
- See how many tokens each chat has used, teammates included.
- Long chats are summarised automatically, and you can read the summary.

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
3. A page opens in your browser and guides you through the rest.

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
| Grey | Free, waiting for a job |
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

**A plan and an API key are paid separately.** A ChatGPT plan works here by signing in. A Claude plan does not: Anthropic does not allow other apps to offer that sign-in, so Claude needs an API key with its own credit. Some companies, such as Google with Gemini, usually give a free allowance on their keys.

The ChatGPT sign-in is the one built into Hermes. OpenAI now has a newer sign-in for open-source apps, and Backroom Crew will move to it when Hermes supports it. Until then the sign-in could stop working; an API key is the fallback.

The AI itself runs at the company you choose. Only the app, your files and your chats are on your computer.

## Privacy and safety

- What you type, and the parts of files the helper reads, are sent to the AI company you picked. This project has no server and collects nothing.
- Your key is stored in plain text in `%LOCALAPPDATA%\BackroomCrew\home\.env`. Anyone who can use your Windows account can read it.
- The desk listens only on your own computer (`127.0.0.1`).
- The helper is told to work in `Documents\Backroom Crew`. **This is an instruction, not a wall.** It can run commands with your Windows account. Commands the engine considers risky wait for your OK, but no filter catches everything. Do not give it access to anything you cannot afford to lose, and keep backups.

## Questions

**Is it free?** The app is free and open source. The AI is not ours: you pay the company you connect, through your plan or your key.

**Does the AI run on my computer?** No. The crew, your files and your chats are on your computer. The thinking happens at the AI company you choose.

**Do I need to know how to code?** No. You type what you want and answer yes or no.

**What if a teammate does something wrong?** Press Stop. Finished files stay, so keep a backup of anything important before you hand it over.

**Can I use my own Hermes?** If Hermes is already installed for your Windows account, Backroom Crew uses that engine, with its own separate settings and chats.

**Can I close the window?** Closing it stops the crew. Minimize it instead.

## Where it is going

Plans, not promises:

- Different AI models for different teammates, for example a cheaper one for simple parts.
- A saved crew: your own named teammates with their own specialties.
- Scheduled jobs.
- A signed installer.

Have an idea? [Open an issue](https://github.com/xwysam/backroom-crew/issues).

## Good to know

This is version 0.2, an early release.

- Teammates make big jobs faster, but they use more tokens. Small jobs stay with the lead.
- Up to three teammates per job. They do not talk to each other, only to the lead.
- Mouse and keyboard control uses Hermes's own driver, [cua-driver](https://github.com/trycua/cua), which is downloaded only when you switch it on. It is experimental, so please report what you see. Watch it while it works, and do not use it for banking, passwords or anything you cannot undo.
- Windows only. No scheduled tasks yet.

## Remove it

Close the app, then delete `%LOCALAPPDATA%\BackroomCrew` and the shortcuts on the desktop and in the Start menu. Your files stay in `Documents\Backroom Crew`.

## Build it yourself

```
pip install pillow
python installer/build.py
```

The result is `dist/BackroomCrew-Setup.exe`. To run from source, use `start.cmd`. Tests: `python tests/crew.py` runs a whole crew with a stand-in AI at no cost, `python tests/languages.py` checks every page in every language, `tests/window.ps1` draws the installer window in every language, and `python tests/newuser.py` goes through setup like a new user (these need Playwright and Chrome; the last one also an installed engine).

## What is in this repository

| | |
|---|---|
| `panel.py`, `panel.html` | The desk: live steps, teammates, approvals |
| `setup.py`, `setup.html` | The first-run guide |
| `gateway.py` | Starts and stops the engine |
| `chats.py` | Chats, summaries and usage |
| `agents/` | What each kind of lead is told |
| `lang/` | All texts, one file per language |
| `plugins/kit-meter/` | Small engine plugin: usage, summaries, teammates |
| `installer/` | The Windows installer |
| `tests/` | Tests and README pictures |

Want to help? See [CONTRIBUTING.md](CONTRIBUTING.md). Found a security problem? See [SECURITY.md](SECURITY.md).

## Built on

[Hermes Agent](https://github.com/NousResearch/hermes-agent) by Nous Research is the engine. Backroom Crew is an independent project and is not made or endorsed by Nous Research or any AI company. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

[MIT licence](LICENSE).
