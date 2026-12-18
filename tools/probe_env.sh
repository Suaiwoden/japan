#!/usr/bin/env bash
# Phase 0 环境探测（只读，不修改系统）
set -u
echo "== date =="; date
echo "== host =="; uname -a; whoami; pwd
echo "== os =="; (grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release || true)
echo "== cpu =="; grep -m1 -E 'Hardware|model name' /proc/cpuinfo || true; echo "cores: $(nproc)"
echo "== memory =="; free -h
echo "== disk =="; df -h / /storage/emulated/0 2>/dev/null
echo "== java =="; java -version 2>&1 | head -3
echo "== android toolchain =="
for c in gradle adb sdkmanager avdmanager; do printf "%-12s" "$c"; command -v "$c" || echo MISSING; done
echo "ANDROID_HOME=${ANDROID_HOME:-} ANDROID_SDK_ROOT=${ANDROID_SDK_ROOT:-}"
echo "== general tools =="
for c in git curl wget ffmpeg python3 pip3 node npm unzip zip; do printf "%-8s" "$c"; command -v "$c" || echo MISSING; done
python3 -V
echo "== android package manager reachable? =="
ls -l /system/bin/am /system/bin/pm 2>/dev/null || echo "not visible"
echo "== storage gate dir =="
ls -d /storage/emulated/0/gate 2>/dev/null || echo "no gate dir"
