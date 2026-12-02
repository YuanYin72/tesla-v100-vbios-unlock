# 贡献指南 / Contributing

谢谢你看这个仓库。它是一份**实测记录 + 可复现步骤**，不是通用软件。贡献前请读
`docs/09-verification.md` 和 `DISCLAIMER.md`。
Thanks for stopping by. This is a **measurement log + reproducible procedure**, not
general-purpose software. Read `docs/09-verification.md` and `DISCLAIMER.md` first.

## 能提什么 / What we welcome

- **纠错**：任何数字、偏移、读数和你的实测不符——请附**源日志原文**（file:line）与
  你的卡信息（型号、驱动版本、上报固件版本）。这是最有价值的贡献。
- **可复现性**：在**别的卡/别的固件**上验证某一步，报告差异。
- **文档**：笔误、翻译、命令写错。
- Corrections backed by source-log quotes (file:line) + your card info (model,
  driver version, reported firmware version). Reproducibility reports on other
  cards/firmware. Doc typos/translation/command fixes.

## 不要提什么 / What we do NOT accept

- **任何固件、vBIOS 镜像、驱动包、DLL/SYS、dump 文件**——PR 里出现二进制一律拒绝。
- 任何能**直接刷写**的成品、或指向盗版/未授权固件的链接。
- 鼓励或指导**改板、写 OTP/熔丝、物理飞线**的内容——本项目已明确否决这些路线
  （见 `docs/07-negative-results.md`）。
- No firmware/images/drivers/binaries/dumps in PRs. No ready-to-flash artifacts or
  links to pirated/unauthorized firmware. No instructions encouraging board rework,
  OTP/fuse burning or physical mods — those routes are explicitly rejected here.

## 怎么提 / How

1. 先开 issue 说明你要改什么、证据是什么。Open an issue first with evidence.
2. 一个 PR 只做一件事。Keep one PR to one change.
3. 涉及数字的改动，请在 PR 描述里贴**源日志 file:line**。Cite source file:line.
4. 不要提交 `my-dump/`、`scratch/` 等本地目录（已被 `.gitignore` 忽略）。
   Don't commit local dump/scratch dirs (gitignored).

## 许可证 / License

贡献即表示你同意以 **GPL-3.0** 发布你的贡献（见 `LICENSE`）。
By contributing you agree your contribution is licensed under **GPL-3.0**.
