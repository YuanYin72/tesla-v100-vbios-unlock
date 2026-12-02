#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# WHAT:      Applies a VBIOS payload on Linux: unloads the NVIDIA modules, takes
#            the GPU off the PCI bus, reloads nvidia only, writes the payload as
#            the binary `vbios` key of the module's registry interface, then
#            rescans the bus so the driver initialises from your image. Changes
#            nothing persistent — the override lives in the module's registry
#            table and disappears on rmmod or reboot.
# DOC:       docs/01-injection.md, docs/08-flashing-lessons.md, docs/09-verification.md
# INPUT:     A 327,680-byte payload (tools/build_payload.py) and the GPU's PCI
#            address. Root required. Run it from a TTY or SSH session: it WILL
#            tear down the graphical session.
# OUTPUT:    Nothing on disk. The override is applied in kernel memory; the
#            post-condition is checked with nvidia-smi.
# ROLLBACK:  sudo rmmod nvidia_drm nvidia_modeset nvidia_uvm nvidia && \
#            sudo modprobe nvidia nvidia_uvm nvidia_modeset nvidia_drm
#            (or just reboot). The physical ROM is never written.
# ---------------------------------------------------------------------------
set -euo pipefail

PAYLOAD="${1:-}"
PCI="${2:-}"
EXPECT_SIZE=327680

usage() {
  cat <<EOF
usage: sudo $0 <payload.bin> [PCI-address]

  payload.bin    327,680 bytes, produced by tools/build_payload.py
  PCI-address    e.g. 0000:04:00.0   (default: auto-detect via lspci)

example:
  sudo $0 payload.bin 0000:04:00.0
EOF
  exit 2
}

[ -n "$PAYLOAD" ] || usage
[ -f "$PAYLOAD" ] || { echo "payload not found: $PAYLOAD" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "must run as root" >&2; exit 1; }

size=$(stat -c %s "$PAYLOAD" 2>/dev/null || stat -f %z "$PAYLOAD")
if [ "$size" -ne "$EXPECT_SIZE" ]; then
  echo "payload is $size bytes, expected $EXPECT_SIZE" >&2
  echo "a raw dump is NOT a payload: payload = dump[0xA00:0x50A00]" >&2
  exit 1
fi

# 10de:1db1 = Tesla V100 (GV100). Do not guess: a wrong BDF removes the wrong device.
if [ -z "$PCI" ]; then
  PCI=$(lspci -d 10de:1db1 -D 2>/dev/null | awk 'NR==1{print $1}')
  [ -n "$PCI" ] || { echo "no 10de:1db1 device found; pass the PCI address explicitly" >&2; exit 1; }
fi
DEV="/sys/bus/pci/devices/$PCI"
[ -d "$DEV" ] || { echo "no such PCI device: $PCI" >&2; exit 1; }

echo "payload : $PAYLOAD ($size bytes)"
echo "device  : $PCI"
echo
echo "This unloads the NVIDIA driver and rescans the PCI bus."
echo "The graphical session will drop. Press Ctrl-C now to abort."
sleep 5

echo "[1/5] unloading modules"
modprobe -r nvidia_drm nvidia_modeset nvidia_uvm nvidia 2>/dev/null || \
  rmmod nvidia_drm nvidia_modeset nvidia_uvm nvidia 2>/dev/null || true

echo "[2/5] removing $PCI from the bus"
echo 1 > "$DEV/remove"

echo "[3/5] loading nvidia (display device only)"
modprobe nvidia

echo "[4/5] writing the vbios override"
# The registry interface wants the literal prefix 'vbios=' followed by the raw
# payload bytes. Nothing is parsed here — that is exactly what the driver does.
{ printf 'vbios='; cat "$PAYLOAD"; } > /proc/driver/nvidia/registry

echo "[5/5] rescanning the bus"
echo 1 > /sys/bus/pci/rescan
sleep 3

echo
echo "--- post-conditions ---"
if ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "nvidia-smi not in PATH; verify manually (see docs/09-verification.md)"
  exit 0
fi
nvidia-smi --query-gpu=name,vbios_version,clocks.max.sm,power.limit \
           --format=csv 2>&1 || {
  echo "driver did not come back -> rollback:" >&2
  echo "  rmmod ... && modprobe nvidia nvidia_uvm nvidia_modeset nvidia_drm" >&2
  exit 1
}
echo
echo "now run the four-part gate in docs/09-verification.md before keeping this."
echo "rollback: sudo rmmod nvidia_drm nvidia_modeset nvidia_uvm nvidia && \\"
echo "          sudo modprobe nvidia nvidia_uvm nvidia_modeset nvidia_drm"