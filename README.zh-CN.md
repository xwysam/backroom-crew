# AI 伙计

[English](README.md)

**你当掌柜，AI 当伙计。**

AI 伙计是一个 Windows 小软件：在你自己的电脑上请一个 AI 助手，它在干什么，都用大白话显示给你看。干活途中你可以插话、叫停，有风险的事它要先问你。

![工作台](docs/desk-zh.png)

## 能做什么

- **五步装好：** 选语言、连 AI、试一句话、挑一个伙计，全程不用敲命令。
- **每一步都看得见：** 显示的是"正在上网查资料""正在写 报告.txt"，不是一堆代码。
- **你说了算：** 干活时可以插话、可以叫停；有风险的命令，一次一次等你点头。
- **记得聊过什么：** 每个对话都有记录。聊得太长会自动压缩成摘要，摘要你也能看。
- **用量看得见：** 这个对话用了多少 token、什么时候会压缩，都写着。
- **九种语言：** 简体中文、繁體中文、English、日本語、한국어、Español、Français、Deutsch、Português。安装窗口和工作台会自动用你电脑的语言。除了中文和英文，其他语言还没有请母语者看过，欢迎指正：每种语言就是 `lang/` 里的一个文件。

## 安装

1. 到[最新版本](https://github.com/xwysam/backroom-crew/releases/latest)页面下载 `BackroomCrew-Setup.exe`。
2. 双击，按"开始安装"。要几分钟，占约 2.5 GB，不需要管理员密码。
3. 装好后会自动打开网页，一步步带你设置。

**Windows 很可能会提示"未知发布者"。** 这个文件还没有数字签名。你可以拿它的 SHA-256 和发布页里的 `SHA256SUMS.txt` 对一下，也可以用这里的代码自己打包。

需要 64 位 Windows 10 或 11、6 GB 空闲硬盘，并且能上网。

## 能用哪些 AI

| | 怎么连 | 谁收费 |
|---|---|---|
| ChatGPT | 在 OpenAI 官方网页登录 | 算在你的 ChatGPT 会员用量里 |
| Claude、OpenAI API、Gemini、DeepSeek、Kimi、GLM、通义千问、Grok、OpenRouter | 粘贴 API 密钥 | 对应的公司，通常用多少付多少 |

**会员和 API 密钥是分开收费的。** 有 ChatGPT 会员，在这里登录就能用。Claude 会员用不上：Anthropic 不允许别的软件提供这种登录，所以 Claude 要用密钥，另外充值。有些公司的密钥通常有免费额度，比如 Google 的 Gemini。

ChatGPT 登录用的是 Hermes 自带的方式。OpenAI 现在给开源软件准备了新的登录方式，等 Hermes 支持后就会换过去。在那之前，这种登录有可能失效，到时可以改用密钥。

AI 本身在你选的那家公司的服务器上运行。在你电脑上的，是这个软件、你的文件和聊天记录。

## 隐私和安全

- 你打的字，还有伙计读到的文件内容，会发给你选的那家 AI 公司。本项目没有服务器，不收集任何东西。
- 密钥以明文存在 `%LOCALAPPDATA%\BackroomCrew\home\.env`，能用你 Windows 账号的人就能看到。
- 工作台只在你自己的电脑上打开（`127.0.0.1`）。
- 伙计被要求只在"文档\Backroom Crew"里干活。**这只是嘱咐，不是一堵墙。** 它能用你的 Windows 账号运行命令，引擎认为有风险的命令会先等你点头。丢不起的东西别交给它，记得备份。

## 还没做到的

现在是 0.1 版。

- 一次只有一个伙计。几个伙计一起分工，是下一步要做的大事。
- 只支持 Windows。
- 还不能定时干活。

## 卸载

关掉软件，删除 `%LOCALAPPDATA%\BackroomCrew` 文件夹，再删掉桌面和开始菜单的快捷方式。你的文件会留在"文档\Backroom Crew"。

## 自己打包

```
pip install pillow
python installer/build.py
```

结果是 `dist/BackroomCrew-Setup.exe`。直接运行源代码用 `start.cmd`。测试有三个：`python tests/languages.py` 检查每种语言的每个网页，`tests/window.ps1` 画出每种语言的安装窗口，`python tests/newuser.py` 像新用户那样走一遍设置（需要 Playwright 和 Chrome，最后一个还需要装好的引擎）。

## 用到的项目

引擎是 Nous Research 的 [Hermes Agent](https://github.com/NousResearch/hermes-agent)。AI 伙计是独立项目，不是 Nous Research 或任何 AI 公司出品，也没有得到它们的背书。详见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)。

[MIT 许可证](LICENSE)。
