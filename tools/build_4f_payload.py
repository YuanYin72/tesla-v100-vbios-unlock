# ---------------------------------------------------------------------------
# 用途: 按 firmware/4f-ladp20.patch.json，从 88.00.4F.00.09 基座重建定稿 payload
#       （18 条内容补丁 + 3 个前缀累加零和块尾），并核对 sha256
# 动哪个字段/寄存器: 只改镜像文件内的字节（payload 坐标）；不碰寄存器、不写 flash
# 输入: --rom <dump.rom> 或 --payload <payload.bin>，加 --out <文件>（见 --help）
# 回退: 输入只读、输出是另一个文件，删掉输出即可；要恢复原厂就删注册表覆盖（docs/01）
# 对应 docs: docs/10-firmware-patch.md、docs/11-base-image-4f-vs-13.md
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# WHAT:      Rebuilds the finalized 4f payload from a stock 88.00.4F.00.09 image by
#            applying the byte patches declared in firmware/4f-ladp20.patch.json and
#            then re-deriving the three prefix-accumulating zero-sum block tails.
#            No field offset, no field value is hard-coded here: everything comes
#            from the manifest, so the two stay in sync by construction.
# DOC:       docs/10-firmware-patch.md, docs/11-base-image-4f-vs-13.md,
#            docs/SOURCES.md
# INPUT:     A 88.00.4F.00.09 image, either
#              * a full 330,240-byte NVGI container (`--rom`), payload = rom[0xA00:0x50A00]
#              * or the 327,680-byte payload alone (`--payload`).
#            A 88.00.13.00.02 image is REFUSED: same silicon, different container.
# OUTPUT:    A new file (`--out`), never inside this repository and never over an input.
# ROLLBACK:  Nothing is written to flash. Discard the output file; the base image you
#            passed in is opened read-only. See docs/08-flashing-lessons.md for why
#            the physical-flash route is not the default and is not automated here.
# ---------------------------------------------------------------------------
"""从 88.00.4F.00.09 基座重建定稿 payload（4f-ladp20）。

用法 / Usage:

    python tools/build_4f_payload.py --payload stock_payload.bin --out out.bin \\
        --expect 9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c
    python tools/build_4f_payload.py --rom fw_stock.rom --out out.bin
    python tools/build_4f_payload.py --rom my_card_dump.rom --out out.bin   # 13 基座 -> 拒绝

行为 / Behaviour:
  * 基座校验：长度必须 327,680 B，版本串必须 88.00.4F.00.09（大小写不敏感）。
  * 识别为 88.00.13.00.02 时**直接拒绝**（退出码 1）——那是另一套封装，块边界与前缀和
    都不同，见 docs/11-base-image-4f-vs-13.md。
  * 每条补丁都先校验 old 字节；对不上就停（说明基座不是清单验证过的那张，退出码 1）。
  * 块尾按偏移升序重算：payload[tail] = (-sum(payload[0:tail])) & 0xFF。
  * 给了 --expect 就比对输出 sha256，不等则退出码 1。

设计约束 / Design constraints:
  * 纯标准库（argparse / hashlib / json / re / sys / pathlib），无第三方依赖。
  * 只读写本地文件；不做任何 git / 网络 / 设备操作。
  * 补丁清单是唯一事实来源；本脚本不认识的字段一律不碰。
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = REPO_ROOT / "firmware" / "4f-ladp20.patch.json"

# ── 驱动/容器接口常量（docs/01-injection.md「payload 格式」）───────────────────
ROM_PAYLOAD_START = 0x0A00   # payload 在 NVGI 容器内的起始偏移
PAYLOAD_LENGTH = 0x50000     # 327,680 B

EXPECTED_VERSION = "88.00.4F.00.09"   # 唯一受支持的基座
REJECTED_VERSION = "88.00.13.00.02"   # 本卡物理 EEPROM：另一套封装，必须拒绝

VERSION_RE = re.compile(rb"88\.00\.[0-9A-Fa-f]{2}\.[0-9A-Fa-f]{2}\.[0-9A-Fa-f]{2}")
VERSION_SCAN_BYTES = 0x1000   # 版本串在容器 2753 (0xAC1)、payload 193 (0x0C1)，都在前 4 KiB

EXIT_OK = 0
EXIT_REJECTED = 1             # 基座被拒 / old 字节不符 / sha256 不符


class BaseRejected(Exception):
    """基座不是本补丁清单能作用的那张镜像。"""


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def find_version(blob):
    """返回 (版本串, 偏移)；找不到返回 (None, None)。"""
    m = VERSION_RE.search(blob[:VERSION_SCAN_BYTES])
    if not m:
        return None, None
    return m.group(0).decode("ascii"), m.start()


def load_manifest(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            man = json.load(fh)
    except FileNotFoundError:
        raise SystemExit("找不到补丁清单 / manifest not found: %s" % path)
    except ValueError as exc:
        raise SystemExit("补丁清单不是合法 JSON / manifest is not valid JSON: %s: %s"
                         % (path, exc))
    for key in ("base", "target", "checksum_rule", "patches"):
        if key not in man:
            raise SystemExit("补丁清单缺少字段 / manifest missing key '%s': %s" % (key, path))
    return man


def read_base_bytes(args):
    """按 --rom / --payload 读出 payload 字节，并做版本 + 长度校验。"""
    if args.rom:
        raw = Path(args.rom).read_bytes()
        version, off = find_version(raw)
        label = "rom"
    else:
        raw = Path(args.payload).read_bytes()
        version, off = find_version(raw)
        label = "payload"

    if version is None:
        raise BaseRejected(
            "在 %s 的前 4 KiB 里找不到 `88.00.xx.xx.xx` 版本串，无法确认基座 / "
            "no version string in the first 4 KiB of the %s" % (label, label))

    if version.upper() == REJECTED_VERSION:
        raise BaseRejected(
            "该镜像是另一套封装，本补丁不适用，见 docs/11-base-image-4f-vs-13.md\n"
            "  detected version : %s (offset %d)\n"
            "  this image is NOT the 4f base: different container, different block\n"
            "  boundaries, non-zero prefix sums. See docs/11-base-image-4f-vs-13.md."
            % (version, off))

    if version.upper() != EXPECTED_VERSION:
        raise BaseRejected(
            "基座版本 %s 不是 %s，本补丁只对 4f 基座生效 / base version %s is not %s"
            % (version, EXPECTED_VERSION, version, EXPECTED_VERSION))

    if label == "rom":
        payload = raw[ROM_PAYLOAD_START:ROM_PAYLOAD_START + PAYLOAD_LENGTH]
    else:
        payload = raw

    if len(payload) != PAYLOAD_LENGTH:
        raise BaseRejected(
            "payload 长度 %d B，应为 %d B（= rom[0x0A00:0x50A00]）/ payload length %d != %d"
            % (len(payload), PAYLOAD_LENGTH, len(payload), PAYLOAD_LENGTH))

    return payload, version, off, label


def apply_patches(img, patches):
    """逐条校验 old 字节后写入 new 字节；返回实际改动的 patch 列表。"""
    applied = []
    for patch in patches:
        off = patch["offset"]
        length = patch["length"]
        old = bytes.fromhex(patch["old_hex"])
        new = bytes.fromhex(patch["new_hex"])
        if len(old) != length or len(new) != length:
            raise SystemExit("清单自相矛盾 / manifest inconsistent at %s: length=%d old=%dB new=%dB"
                             % (patch.get("offset_hex", off), length, len(old), len(new)))
        if off < 0 or off + length > len(img):
            raise SystemExit("补丁越界 / patch out of range at %s" % patch.get("offset_hex", off))
        actual = bytes(img[off:off + length])
        if actual != old:
            raise BaseRejected(
                "基座在 %s 处的字节是 %s，清单期望 %s —— 这不是清单验证过的基座 / "
                "byte mismatch at %s: got %s, expected %s"
                % (patch.get("offset_hex", off), actual.hex(), old.hex(),
                   patch.get("offset_hex", off), actual.hex(), old.hex()))
        img[off:off + length] = new
        applied.append(patch)
    return applied


def fix_block_tails(img, tails):
    """按偏移升序重算块尾：payload[tail] = (-sum(payload[0:tail])) & 0xFF。"""
    fixed = []
    for tail in sorted(tails, key=lambda t: t["offset"]):
        off = tail["offset"]
        before = img[off]
        img[off] = (-sum(img[:off])) & 0xFF
        fixed.append((off, before, img[off]))
    return fixed


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="build_4f_payload.py",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "从 88.00.4F.00.09 基座重建定稿 payload（4f-ladp20）。\n"
            "Rebuild the finalized 4f payload from a 88.00.4F.00.09 base image."),
        epilog=(
            "输入 / INPUT\n"
            "   --rom      完整 330,240 B 的 NVGI 容器；脚本自己切 rom[0x0A00:0x50A00]\n"
            "   --payload  已经切好的 327,680 B payload\n"
            "  88.00.13.00.02 的镜像会被拒绝（退出码 1）——那是本卡物理 EEPROM 的另一套封装。\n"
            "输出 / OUTPUT\n"
            "   --out      新文件；不允许写进本仓库（仓库禁止 *.rom/*.bin），也不会覆盖输入\n"
            "校验 / VERIFY\n"
            "   --expect   期望的 sha256；不一致则退出码 1。定稿值：\n"
            "              9d671da504ce8376fc67d0b78b36622e06c43ccd1f97c74b24e36253c35a726c\n"
            "回退 / ROLLBACK\n"
            "   什么都不写 flash：输入以只读方式打开，输出是独立文件，删掉即可。\n"
            "   物理刷写的风险看 docs/08-flashing-lessons.md。\n"
            "对应文档 / DOCS\n"
            "   docs/10-firmware-patch.md（补丁清单与校验和规则）\n"
            "   docs/11-base-image-4f-vs-13.md（4f 与 13 的区别、为什么 13 不能打）"),
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--rom", metavar="<dump.rom>",
                     help="完整 NVGI 容器（例：原厂 fw_stock.rom / 本卡 card_original_dump.rom）")
    src.add_argument("--payload", metavar="<payload.bin>",
                     help="327,680 B 的 payload（已剔除 0x0A00 头）")
    parser.add_argument("--out", metavar="<file>", required=True,
                        help="输出文件（必须在仓库目录之外）")
    parser.add_argument("--manifest", metavar="<json>", default=str(DEFAULT_MANIFEST),
                        help="补丁清单（默认 firmware/4f-ladp20.patch.json）")
    parser.add_argument("--expect", metavar="<sha256>",
                        help="期望的输出 sha256；不一致则退出码 1")
    parser.add_argument("--quiet", action="store_true", help="只打印结论行")

    args = parser.parse_args(argv)

    manifest = load_manifest(args.manifest)
    out_path = Path(args.out).resolve()
    try:
        out_path.relative_to(REPO_ROOT)
    except ValueError:
        pass
    else:
        raise SystemExit(
            "输出不能写进仓库目录（仓库禁止 *.rom / *.bin，见 .gitignore）/ "
            "refusing to write inside the repository: %s" % out_path)

    say = (lambda *a: None) if args.quiet else print
    src_desc = ("--rom %s -> payload = rom[0x0A00:0x50A00]" % args.rom) if args.rom \
        else ("--payload %s" % args.payload)

    try:
        base, version, ver_off, kind = read_base_bytes(args)
    except BaseRejected as exc:
        print("REJECTED: %s" % exc, file=sys.stderr)
        return EXIT_REJECTED
    except OSError as exc:
        print("读不了输入文件 / cannot read input: %s" % exc, file=sys.stderr)
        return EXIT_REJECTED

    base_sha = sha256(base)
    say("manifest : %s (schema %s, %d patches)"
        % (args.manifest, manifest.get("schema", "?"), len(manifest["patches"])))
    say("input    : %s (%s)" % (src_desc, kind))
    say("base     : %d B  ver %s @%d  sha256 %s" % (len(base), version, ver_off, base_sha))

    recorded_base = manifest["base"]["sha256"]
    if base_sha != recorded_base:
        say("WARN     : 基座 sha256 与清单记录不同（清单 %s…）—— 仍会逐条校验 old 字节"
            % recorded_base[:16])

    img = bytearray(base)
    try:
        applied = apply_patches(img, manifest["patches"])
    except BaseRejected as exc:
        print("REJECTED: %s" % exc, file=sys.stderr)
        return EXIT_REJECTED

    tails = fix_block_tails(img, manifest["checksum_rule"]["tails"])
    out = bytes(img)

    say("patched  : %d/%d 条，共 %d B 内容改动（old 字节全部命中）"
        % (len(applied), len(manifest["patches"]),
           sum(p["length"] for p in applied)))
    say("checksum : " + " / ".join("0x%05X 0x%02X->0x%02X" % (o, b, a) for o, b, a in tails))

    out_sha = sha256(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out)
    say("output   : %s  %d B  sha256 %s" % (out_path, len(out), out_sha))

    target_sha = manifest["target"]["sha256"]
    say("target   : %s  %s" % (target_sha,
                               "MATCH" if out_sha == target_sha else "MISMATCH"))

    if args.expect:
        expect = args.expect.strip().lower()
        if expect.startswith("0x"):
            expect = expect[2:]
        ok = (out_sha == expect)
        print("expect   : %s  %s" % (args.expect, "MATCH" if ok else "MISMATCH"))
        if not ok:
            print("sha256 不一致 / sha256 mismatch: got %s, expected %s"
                  % (out_sha, args.expect), file=sys.stderr)
            return EXIT_REJECTED

    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())