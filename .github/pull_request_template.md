# Pull Request

**不要在本 PR 里附带任何固件、vBIOS 镜像、驱动、DLL/SYS 或 dump 文件。**
**Do not include any firmware, vBIOS image, driver, DLL/SYS or dump files.**

## 这个 PR 做了什么 / What this PR does

## 证据 / Evidence

<!-- 改数字的：贴源日志 file:line。改脚本的：给复现命令与输出。 -->

## 自检 / Checklist

- [ ] 没有二进制/镜像/大日志文件
- [ ] 改动的数字都附了源日志 file:line
- [ ] `.py` 过 `python -m py_compile`；`.ps1` 过 `[scriptblock]::Create`；`.sh` 过 `bash -n`
- [ ] 全文 grep 无本地绝对路径、draft 目录名、序列号、内网 IP、邮箱、token 样式
- [ ] 同意以 GPL-3.0 发布
