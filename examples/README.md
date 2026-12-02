# examples · 两条完整链路 + 回滚 / Two recipes + rollback

- [`windows-final-repro.md`](windows-final-repro.md) — Windows 定稿复现（覆盖 → 设备重启 → 运行期 → 验收）
- [`linux-repro.md`](linux-repro.md) — Linux 复现（PCI remove → 写 vbios= → rescan）
- [`rollback.ps1`](rollback.ps1) — 回滚骨架（撤销三层）

> 所有文件名（`payload.bin`、`your-dump.rom`）都是**占位符**；请替换为你自己的镜像。
> 所有步骤都可能让机器起不来——先读 `docs/08-flashing-lessons.md`、`docs/09-verification.md`，
> 并**先做完整 1 MiB 备份**。
