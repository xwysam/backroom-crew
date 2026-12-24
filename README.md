# Backroom Crew

[中文说明](README.zh-CN.md)

**You run the shop. Your AI works in the back.**

Backroom Crew is a small Windows app that puts an AI helper on your own computer and shows you, in plain words, what it is doing. You can add something while it works, stop it, or say no before it does anything risky.

![The desk](docs/desk-en.png)

## What it does

- **Setup in five steps:** language, AI account, a live test, then pick a helper. No command line.
- **You see every step:** "searching the web", "writing report.txt", instead of a log full of code.
- **You stay in charge:** talk to it while it works, stop it, and approve risky commands one at a time.
- **It remembers a chat:** each chat keeps its history. Long chats are summarised, and you can read the summary.
- **You see the usage:** how many tokens a chat has used, and when it will be compacted.
- **Nine languages:** English, 简体中文, 繁體中文, 日本語, 한국어, Español, Français, Deutsch, Português. The installer and the desk start in the language of your computer. Apart from English and Chinese, the texts have not been checked by native speakers yet. Corrections are welcome: each language is one JSON file in `lang/`.

## Install

1. Download `BackroomCrew-Setup.exe` from the [latest release](https://github.com/xwysam/backroom-crew/releases/latest).
2. Double-click it and press Install. It takes a few minutes and about 2.5 GB. No administrator password is needed.
3. A page opens in your browser and guides you through the rest.

**Windows will probably warn you about an "unknown publisher".** The file is not code-signed yet. Compare its SHA-256 with `SHA256SUMS.txt` in the release, or build it yourself from this source.

Needs 64-bit Windows 10 or 11, 6 GB of free disk space and an internet connection.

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
- The helper is told to work in `Documents\Backroom Crew`. **This is an instruction, not a wall.** It can run commands with your Windows account. Commands the engine considers risky wait for your OK. Do not give it access to anything you cannot afford to lose, and keep backups.

## Not there yet

This is version 0.1.

- One helper at a time. A crew that works together is the next big step.
- Windows only.
- No scheduled tasks.

## Remove it

Close the app, then delete `%LOCALAPPDATA%\BackroomCrew` and the shortcuts on the desktop and in the Start menu. Your files stay in `Documents\Backroom Crew`.

## Build it yourself

```
pip install pillow
python installer/build.py
```

The result is `dist/BackroomCrew-Setup.exe`. To run from source, use `start.cmd`. Tests: `python tests/languages.py` checks every page in every language, `tests/window.ps1` draws the installer window in every language, and `python tests/newuser.py` goes through setup like a new user (these need Playwright and Chrome; the last one also an installed engine).

## Built on

[Hermes Agent](https://github.com/NousResearch/hermes-agent) by Nous Research is the engine. Backroom Crew is an independent project and is not made or endorsed by Nous Research or any AI company. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

[MIT licence](LICENSE).
