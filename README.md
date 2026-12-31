![Backroom Crew](docs/banner-en.png)

[中文说明](README.zh-CN.md) | [Download](https://github.com/xwysam/backroom-crew/releases/latest) | [Try it for free](docs/free-ai.md) | [What is new](CHANGELOG.md) | [Report a problem](https://github.com/xwysam/backroom-crew/issues)

# Backroom Crew

[![Newest version](https://img.shields.io/github/v/release/xwysam/backroom-crew?label=newest%20version&color=e0a800)](https://github.com/xwysam/backroom-crew/releases/latest)

### Say it once. An AI crew plans the work, does it, checks it and hands you the finished result.

An ordinary AI assistant gives you an answer. Backroom Crew gives you **a team that answers for its own quality**.

One sentence from you becomes a battle plan: who does which step, what comes first, what runs side by side, and how strong a model each step deserves. Then the crew goes to work. It researches the web, writes files, draws pictures, cuts films, runs programs and, with your permission, takes the mouse and keyboard. **Every step has to pass an independent check before the next one begins.** Work that falls short goes back with the reason, and every finished job makes the next one better.

And you can watch all of it. No terminal and no wall of logs: a living command desk, and a flow chart you can change at any moment.

**Free, open source, on your own Windows PC. You run the shop. The crew runs the back room.**

![The home page: the lead, the flow chart and the crew at work](docs/desk-en.png)

## What makes it different

| | |
|---|---|
| **A crew, not a chat box** | One lead plans, delegates and combines. Every member has its own specialty, memory and task. |
| **AI that designs the workflow** | Say what you want done and it draws the whole chart, then tunes it for least usage, best result or speed. |
| **You see how it is done** | Every step plays as a small scene while it happens: the chart grows, results come in, a text is written. Play it again whenever you like. |
| **It tells you what it can do** | One button shows everything it can do, with sentences to tap. No need to know what to ask for. |
| **It checks and repairs its own work** | Three layers of checks. If something fails, the approach changes, never the goal. |
| **It gets better with use** | It learns from jobs that went well and jobs that got stuck, and proposes improvements. You approve each one. |
| **Careful with your budget** | Light models for easy steps, strong ones where they count, tools only when needed. |
| **It arrives with your memory** | Bring over what Claude and ChatGPT know about you, and it works your way from day one. |
| **You stay in command** | Risky commands stop for your decision. Step in, change your mind, or halt everyone with one button. |

## Know nothing about AI? Just talk

![The guide with lessons, step by step](docs/guide-en.png)

- **Connect one AI**, for example with your ChatGPT login or a key from Claude, DeepSeek and others. After that you only chat.
- **"I want to make videos. Set everything up for me."** The lead asks what matters, recommends the smallest setup that does it, says what it costs, and gives you a button for each login. Then it makes a first small result to prove that it works.
- **It knows the services**: which one is good for what, how to connect it, and today's prices, looked up before it answers. fal.ai, Comfy Cloud, Runway, Higgsfield, HeyGen and Replicate connect with their own login. For services that only give a key there is an encrypted key safe; the AI never sees the key.
- **A film director on board.** Story, shot list, camera, light and prompts, a cheap test before the expensive version, and a check of every shot.
- **Before anything costs money, you see what for and how much.**

## Flow charts: a big job on one clear page

![The flow chart of a job, with three ways to improve it](docs/design-en.png)

**Let the AI design it, you decide**
- Tell the helper what you need. It draws the steps, picks the people, sets the order and what counts as done, and **waits until you press Start**.
- Already have a chart? Choose "Let the helper improve it" and say what matters most: least usage, best result or fastest.

**Or build it yourself, like building blocks**
- Drag a member in and you have a step. Pull a line from a dot and you have an order.
- Every step can be changed on its own: who does it, what to do, what counts as done, which model.
- Steps can follow each other, run side by side, or send work back to an earlier step until it is right, with a limit on the rounds.
- Keep the charts that work well and use them again.

**The whole crew on one map**
- Who works for whom, who is doing what, who hands results to whom: it is written on the lines. Click a member for its settings, or a job to see how far it is.

![The whole crew and the jobs in their hands](docs/crew-en.png)

*Every screenshot on this page is the real program, filled with example content.*

## The quality loop: nothing goes on unchecked

```
goal ──► plan ──► do ──► self-check ──► independent check ──► next step ──► final check ──► you
                  ▲                            │
                  └──── repair, with reason ───┘
```

- **Three layers.** The member audits its own work, the app inspects the files themselves, and an AI that did not do the work delivers the verdict. At the end the whole job is measured once more against what you asked for. A check that could not run never counts as passed.
- **All faults at once.** Work that comes back carries the full list, and the same mistake is corrected everywhere, which saves rounds.
- **Another way, never a lower goal.** At most two repairs, the second one with a stronger model if needed. After that the lead studies the failure and may choose another way, another member or smaller steps.
- **The last word is yours.** Try again, change the goal, or accept it. No endless loops, no hidden failures.

## Every job makes the next one better

- The crew keeps a record of its charts: what was right the first time, what came back and why, how many tokens a step took.
- From that it proposes concrete improvements: a rule for a member to remember, a skill to turn on, a chart to keep.
- For work that keeps coming back it searches online for a fitting skill, scans it and presents it to you.
- Nothing changes until you press Use it, and everything can be taken back. It never installs a skill by itself and never rewrites its own program.

![Getting better](docs/better-en.png)

*The page with example numbers.*

## What it can do for you

| | |
|---|---|
| **Research** | Search the web, read, compare, collect sources, sum up |
| **Write** | Articles, plans, notices, Word, Excel, PDF |
| **See and hear** | Pictures, documents, recordings and videos: just drag them in |
| **Draw** | Describe a picture and get it right in the chat |
| **Cut films** | Pictures and clips become a video with voice, subtitles and music |
| **Tidy up** | Create, edit, find and sort the files in your work folder |
| **Connect** | Mail, calendars, Notion, Canva, Todoist, and AI services such as fal.ai, Comfy Cloud, Runway or HeyGen |
| **Keep time** | "Every morning at eight, tell me what is in my calendar" |
| **Use your PC** | Run programs and scripts; with your yes, click and type in ordinary programs (experimental) |

**Say it, and the desk arranges itself**
- "Put a clock on the right", "add a member who is good at numbers", "do the research before the writing": the lead simply does it.
- What only you can give, such as a login or a file, is asked for before the work, one button each.

**A task board that runs itself**
- Drop a task on the board. Members pick up what fits them and work through it. Drag a card to change who does it or what comes first.
- Chain cards, so the next one starts with the result of the one before. Send a card back with a note when you want it different.

![The task board](docs/board-en.png)

**The right AI for each step**
- The lead judges how hard each part is: easy ones go to a light model with little thinking, hard ones to a strong model that thinks longer. You can set the model for each level yourself.
- One page shows what is left of each plan or balance, when it is full again, and what was used here.
- In one small two-step test job, sorting the tools by domain cut the tokens to about half. Your numbers will differ.

![AIs and limits](docs/ais-en.png)

**Bring your memory along**
- The first screen asks whether you want your habits and projects from Claude or ChatGPT here.
- Let it find what Claude Code and Codex keep on this computer, drop in the ZIP you exported, or paste an answer from the assistant itself.
- You see everything first and tick what comes over. One switch turns it off, and you can remove it at any time.

<img src="docs/move-en.png" width="720" alt="The first screen asks whether to bring over the memory from Claude or ChatGPT, with one button for yes and one for no">

**Command it from your phone**
- Turn on Phone on the computer and scan the code once. After that, the icon on your home screen is enough to give tasks, say yes or no and open files.
- Off until you turn it on. Logins, keys and settings can only be changed on the computer, and every phone can be removed.
- The phone must be on the same Wi-Fi; from elsewhere you need Tailscale. The connection on your Wi-Fi is not encrypted, so use it only on a network you trust.

<details>
<summary><b>More detail: files, pictures, films, mouse and keyboard, skills, mail, posting</b></summary>

- **Pictures, documents, recordings and videos:** press the paper clip, drag a file in or paste a screenshot. Files are prepared on your PC first, so this works with every AI you connect: one that can see gets the picture, any other gets the words on it, or help from another AI you connected.
- **Making pictures:** works with ChatGPT, OpenAI, OpenRouter and Grok. Off until you switch it on, because every picture uses up your plan or credit.
- **Films:** camera moves, a voice, subtitles and music are made on your computer for free. Shots that really move are made by a company, only after you have seen the price and said yes.
- **Mouse and keyboard (experimental):** off until you switch it on. It asks first, and again before it pays, sends or deletes. Windows whose title or tabs look like passwords or keys are not sent to the AI.
- **Skills:** instructions for one kind of work, such as Word and Excel files, PDFs or posters, in the common `SKILL.md` format of Claude Code, Codex and Hermes. Search for one, paste a GitHub address, or use those already on your computer. Every skill is scanned first, and one that looks dangerous is refused. A scan does not catch everything, so add only skills whose author you trust.
- **Mail, calendar and services:** mail connects with an app password, services through their own login pages. Reading goes by itself. Sending a mail or changing something always asks you.
- **Posting:** words and pictures are prepared so that you only copy and save. Posting in your own browser is possible, but off: websites may not allow it and can limit your account.
- **Chats:** see how many tokens each chat has used, teammates included. Long chats are summarised automatically, and you can read the summary.
- **Nine languages:** English, 简体中文, 繁體中文, 日本語, 한국어, Español, Français, Deutsch, Português. The app starts in the language of your computer. Apart from English and Chinese, the texts have not been checked by native speakers yet; corrections are welcome in `lang/`.

</details>

**It explains itself.** On the first start the lead shows you around the desk, and the guide says how everything works and what it cannot do.

![The guide](docs/guide-en.png)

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

**Or with one line.** Press the Windows key, type `powershell`, press Enter and paste this:

```powershell
irm https://raw.githubusercontent.com/xwysam/backroom-crew/main/get.ps1 | iex
```

It downloads the same file, compares it with the published checksum and opens it. [Read the script](get.ps1) first if you like.

**When you download with the browser, Windows will probably warn you about an "unknown publisher".** The file is not code-signed yet. With the command that window normally does not appear; Smart App Control, where it is on, can still block the program. Compare its SHA-256 with `SHA256SUMS.txt` in the release, or build it yourself from this source.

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

Finished files are in `Documents\Backroom Crew`. Next time, double-click **Backroom Crew** on the desktop. When there is a new version, the home page offers it: one press, and your chats and settings stay. (From 0.5.0 or older, install the new version by hand once.)

## Which AI can I use?

| | How to connect | Who charges you |
|---|---|---|
| ChatGPT | Sign in on OpenAI's own page | Counts toward your ChatGPT plan |
| Claude, OpenAI API, Gemini, DeepSeek, Kimi, GLM, Qwen, Grok, OpenRouter, Meta Muse | Paste an API key | That company, usually by use |
| Any other service that is "OpenAI compatible", or a model on your own computer (Ollama, LM Studio) | Enter its address and key | That service; your own model costs nothing |

New to API keys? The app walks you through it step by step: which page to open, which button to press, how to pay, and what to do when it does not work.

**A plan and an API key are paid separately.** A ChatGPT plan works here by signing in. A Claude plan does not: Anthropic does not allow other apps to offer that sign-in, so Claude needs an API key with its own credit. Some companies, such as Google with Gemini, usually give a free allowance on their keys.

The ChatGPT sign-in is the one built into Hermes. OpenAI now has a newer sign-in for open-source apps, and Backroom Crew will move to it when Hermes supports it. Until then the sign-in could stop working; an API key is the fallback.

The AI itself runs at the company you choose. Only the app, your files and your chats are on your computer.

## Privacy and safety

- What you type, and the parts of files the helper reads, are sent to the AI company you picked. This project has no server and collects nothing.
- Once a day the app asks GitHub for the number of the newest version. When it looks for a useful skill, a few search words go to the public places where skills are shared. Both stop when you turn off "Look by itself" under Getting better.
- The record of your jobs and the error report stay on your computer. The record is read by the AI you connected when it looks for improvements. Deleting a chat deletes its record, too.
- What you bring over from another assistant is copied to `%LOCALAPPDATA%\BackroomCrew\home\brought`. While the switch is on, your habits go to the AI you connected with each message, and project notes when a job needs them. Known kinds of keys and passwords are hidden, but look through the list before you bring it over.
- Your key is stored in plain text in `%LOCALAPPDATA%\BackroomCrew\home\.env`. Anyone who can use your Windows account can read it.
- Pictures, scans, recordings and videos are prepared on your computer. The listening program ([whisper.cpp](https://github.com/ggml-org/whisper.cpp), about 200 MB) is downloaded only when you press Install; the sound itself is never sent. The pictures and the text your AI looks at do go to its company.
- Mail passwords are encrypted for your Windows account and never shown to the AI. Mails, events and pages the lead reads for you do go to the AI company you connected. To look for a service, a few search words go to the public MCP directory.
- Messages on the phone travel through the free service [ntfy](https://ntfy.sh) and are off until you switch them on. They say only that something is ready, unless you allow more.
- Updates come from the releases of this project and are taken only with a valid signature.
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

- A signed installer.
- A version for the Mac.

Have an idea? [Open an issue](https://github.com/xwysam/backroom-crew/issues).

## Good to know

Backroom Crew is young and changes quickly. What each version brought is in the [change log](CHANGELOG.md); the newest one is always [here](https://github.com/xwysam/backroom-crew/releases/latest).

- Teammates make big jobs faster, but they use more tokens. Small jobs stay with the lead.
- Up to three teammates per job, and up to three cards at once on the board (two unless you change it). They do not talk to each other.
- Letting the app choose who does a card uses a few tokens. Pick someone yourself to save them.
- Mouse and keyboard control uses Hermes's own driver, [cua-driver](https://github.com/trycua/cua), which is downloaded only when you switch it on. It is experimental, so please report what you see. Watch it while it works, and do not use it for banking, passwords or anything you cannot undo.
- A video is seen as at most 54 still pictures, so quick movements can be missed. Speech written down from a recording can have wrong names and numbers. Scans and pictures are read by Windows itself, in the languages installed there.
- Bringing memory over was tested with files built after the known export formats, not yet with a real export from ChatGPT or Claude.
- Jobs at a certain time run only while the computer and the app are on. What was missed is said, not made up for in secret.
- Outlook and Hotmail mail cannot be connected yet, because Microsoft does not allow app passwords there. The calendar works.
- The voice in films is the one built into Windows and sounds less natural than a person.
- Windows only.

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
| `move.py`, `move.html` | Brings memory over from Claude and ChatGPT |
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
