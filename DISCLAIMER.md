# 免责声明 / Disclaimer

> 读它。动手之前读它。/ Read this. Read it before you touch anything.

## 1. 硬件风险 / Hardware risk

这是**会让机器起不来的硬件实验**。抬功耗墙、改 HBM 频率、抬轨压都可能导致
花屏、掉卡、无法开机（POST 失败）、甚至不可逆损坏。本项目**真的把一颗 vBIOS
芯片物理擦空过一次**（见 `docs/08-flashing-lessons.md`），也遇到过跨 SKU 固件
导致 `CM_PROB_FAILED_POST_START`。你的卡、你的电源、你的散热，结果你负责。
This is hardware experimentation that **can brick your machine**. Raising the
power wall, changing HBM frequency and raising the rail can cause artifacts,
dropped cards, failed POST, or permanent damage. We physically erased a vBIOS
chip once (see `docs/08-flashing-lessons.md`) and hit `CM_PROB_FAILED_POST_START`
from a cross-SKU firmware. Your card, your PSU, your cooling — your outcome.

## 2. 数据与保修 / Data & warranty

改 vBIOS / 改注册表覆盖可能使保修失效、可能让厂商工具拒绝服务，也可能在系统
更新或驱动升级后失效或变得不稳定。请先备份你自己的原始镜像与关键数据。
Modifying the vBIOS or registry override may void your warranty, may make vendor
tools refuse to service the card, and may break after OS/driver updates. Back up
your own original image and your data first.

## 3. 合规与责任 / Compliance & liability

本项目是个人逆向与实测记录，**不针对任何商业目的**，与 NVIDIA 无关联、未获其
授权或背书。"Tesla"、"V100"、"NVIDIA" 等是其各自所有者的商标，仅用于指代硬件。
在受管制或商用环境中使用前，请自行确认当地法律、保修条款与合规要求。作者对
任何直接或间接损失不承担责任。
This is a personal reverse-engineering and measurement log, not for any commercial
purpose, unaffiliated with and not endorsed by NVIDIA. "Tesla", "V100", "NVIDIA"
are trademarks of their respective owners and are used only to refer to hardware.
Before use in regulated or commercial settings, confirm local law, warranty terms
and compliance yourself. The authors accept no liability for any loss.

## 4. AI 参与 / AI involvement

**本仓库由 AI 辅助整理与撰写，作者本人复核关键数据。** 文档的组织、英文翻译与
部分措辞由 AI 生成；每一个关键数字（频率、电压、功耗、偏移、读数）都以源实验
日志为准，并尽量附上来源行号。即便如此，仍可能存在笔误或遗漏——一旦与你的实测
不符，以你的实测为准，并欢迎提 issue 更正。
**This repository was organized and written with AI assistance; the author
reviewed the key data.** Structure, English translation and some wording are
AI-generated; every key figure (clock, voltage, power, offset, reading) is taken
from the source experiment logs with file:line citations where possible. Errors
may still exist — when in doubt your own measurements win, and corrections via
issues are welcome.
