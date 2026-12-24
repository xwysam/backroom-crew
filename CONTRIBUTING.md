# Helping out

Thank you. You can write in English or Chinese. 中文也可以。

**Fix a translation.** Edit one file in `lang/`. Keep the `{0}` markers. For a new language, copy `lang/en.json`, translate it, and set `_name` (shown in the menu) and `_en` (its English name).

**Report a problem.** Tell us what you asked for, what happened, and your Windows version. The log is `%LOCALAPPDATA%\BackroomCrew\install-log.txt` for the installer. Read it first and remove anything private. Never post an API key.

**Change the code.** Please open an issue first for anything big. Then run:

```
pip install pillow playwright
python tests/languages.py      every page in every language
python tests/crew.py           a whole crew with a stand-in AI, no cost
python tests/newuser.py        the setup guide as a new user
python installer/build.py      then: powershell -STA -File tests/window.ps1
```

The tests need Windows and Chrome. The crew and new-user tests also need an installed engine.

House rules: plain words on every screen, no step hidden from the user, and nothing risky without a yes.
