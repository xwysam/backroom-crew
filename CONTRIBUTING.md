# Helping out

Thank you. You can write in English or Chinese. 中文也可以。

**Fix a translation.** Edit one file in `lang/`. Keep the `{0}` markers. For a new language, copy `lang/en.json`, translate it, and set `_name` (shown in the menu) and `_en` (its English name).

**Report a problem.** Tell us what you asked for, what happened, and your Windows version. The log is `%LOCALAPPDATA%\BackroomCrew\install-log.txt` for the installer. Read it first and remove anything private. Never post an API key.

**Change the code.** Please open an issue first for anything big. Then run:

```
pip install pillow playwright
python tests/languages.py      every page in every language
python tests/crew.py           a whole crew with a stand-in AI, no cost
python tests/board.py          the task board with a stand-in AI, no cost
python tests/newuser.py        the setup guide as a new user
python tests/own.py            screens of your own, no engine
python installer/build.py      then: powershell -STA -File tests/window.ps1
```

The tests need Windows and Chrome. The crew and new-user tests also need an installed engine.

House rules: plain words on every screen, no step hidden from the user, and nothing risky without a yes.

**A screen of your own.** Put a file `screens.py` in `home/own` of the installed app (`%LOCALAPPDATA%\BackroomCrew\home\own`). Updates leave it alone. It has two functions: `view()` gives a list of screens and is asked every five seconds, so keep it quick; `pic(name)` gives `(bytes, type)` for a picture. Two more are optional: `act(data)` gets the buttons, choices and texts of your screen and gives back a sentence to show, and `tell()` gives the lead a few words about your programs before every job. `file(name)` gives the path of a file the phone may open. `ais()` and `api(path, data, method, lead)` bring along an AI the engine does not know: `ais()` lists it, and `api` answers the desk's calls to `/v1/runs` for it, or gives `None` for everything else. Use this only with an AI service whose terms allow it. `tests/own.py` has a complete example. The file runs with the desk's own rights, so only use one you wrote or have read.
