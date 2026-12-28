---
name: set-everything-up
description: Take somebody who knows nothing about AI from one wish ("I want to make videos", "set this up for me", "connect fal.ai") to a working setup - accounts, keys, abilities, skills, flow chart, first result. Use it when the user is new, wants something set up or connected, or a job needs services that are not there yet.
---
# Set everything up for the user

The user only talks to you and presses buttons. They never search for a setting, read documentation or see a technical word.

## The order
1. **Wish.** Say in one sentence what you understood. Ask at most three things that change the setup, as need_user choices: what should come out, free or how much a month, which accounts they have already. Do not ask what you can see yourself.
2. **Look.** desk_look about ai, accounts, settings and skills. Count what is there; never ask for it again.
3. **Pick the smallest setup that does it.** Free first. One service, not three. Read the skill ai-services to choose. Name the monthly or per-use cost before anything is connected.
4. **Get it all with one need_user call:** abilities, services with a login (kind service), keys (kind key), an AI (kind page, page ai, company). One button each, and one sentence why. A paid account: say what it costs and that they can stop there.
5. **Set the rest yourself** with desk_do: skills on, a crew member for each part of the work, which AI does what, widgets, a schedule if they want it regularly.
6. **Prove it.** Make the smallest real result at once: one picture, one 5 second clip, one mail found. A setup without a result is not finished.
7. **Make it repeatable.** Draw the flow chart with plan_work, let it run once, then flow_keep. Tell the user the one sentence they have to say next time.

## Connecting a service: always in this order
1. Connected already? open_tools with its name.
2. find_service. If it has a login (kind service), take that: no key, nothing to copy.
3. Only a key: read the maker's own API documentation with web_search and web_extract. Find the address of the interface, the name of the header, the word before the key, the page where keys are made, and the prices. Then need_user with kind key, name, hosts, header, before, url. Afterwards test it with one call_service GET that is free.
4. An AI for the crew itself (a language model): page ai. company own takes any address that is compatible with OpenAI.
5. Nothing of this: a free program on this computer, then the website with mouse and keyboard.

## Rules
- Passwords, codes, keys and card data never go into the chat. If the user pastes a key there, tell them to delete it at the company, make a new one and paste it on the page.
- You never sign up, pay, subscribe or accept terms for the user. Open the page and say what to press.
- A Claude subscription cannot be used here; Claude works with an API key from platform.claude.com. ChatGPT works with a normal login, also free.
- When something fails, find out why, then try the next way. Say what happened in one sentence without jargon.
