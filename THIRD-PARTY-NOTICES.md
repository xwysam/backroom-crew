# Third-party notices

`installer/install.ps1` is an unmodified copy of the installer from [Hermes Agent](https://github.com/NousResearch/hermes-agent) by Nous Research. The app downloads the Hermes Agent engine itself from its official source during setup (the exact version is in `installer/commit.txt`). Hermes Agent is under this licence:

```
MIT License

Copyright (c) 2025 Nous Research

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

Third-Party Credentials and Fork Notice

Open-source forks and redistributions of Hermes Agent need their own Google
Cloud OAuth client and must not reuse Nous Research's Google Cloud OAuth Client
ID. A fork's or redistribution's own OAuth client will not get Connect with
Gemini access unless it is approved by Google. The MIT License above applies to
the software source code and does not grant permission to reuse Nous Research's
registered client credentials.
```

The app window uses Microsoft Edge WebView2 (`Microsoft.Web.WebView2`), Copyright (C) Microsoft Corporation, under a BSD-style license. Its text is installed as `app/LICENSE-WebView2.txt`.

When you press Install for speech, the app downloads `whisper.cpp` and a Whisper model (Copyright (c) The ggml authors; model Copyright (c) OpenAI) and the Silero VAD model (Copyright (c) Silero Team), all under the MIT license. They are not part of the installer.

Backroom Crew is an independent project. It is not made, endorsed or supported by Nous Research, OpenAI, Anthropic or any other AI provider. Their names are used only to say what the app works with.

The characters in `art/` are original. They were made for this project with an AI image model.

`three.js` is an unmodified copy of `three.module.min.js` r170 from [three.js](https://github.com/mrdoob/three.js). It draws the living stage.

```
The MIT License

Copyright © 2010-2024 three.js authors
```

The licence text is the same as the MIT License above.
