#!/usr/bin/env bash
# Run a trained ACT policy on the SO-101 follower arm (inference on the CPU).
#
# --policy.n_action_steps=30: replan roughly every second instead of executing
# 100 steps (>3 s) blind. Meant to fix the 1–2 cm grasp offset, see LEARNINGS.md #2.
# Don't go much below 20: each replan takes ~250 ms on the CPU and the arm stutters.
#
# Uses LeLab's Python environment because it already has all hardware dependencies.
# Stop LeLab first so the arm and cameras aren't in use twice.
#
# Camera indices (34, 32) can change after replugging; check them in LeLab.
set -euo pipefail

POLICY="${POLICY:-magoedev/act_gnomehat-sort-v1}"
PORT="${PORT:-/dev/ttyACM0}"
ROBOT_ID="${ROBOT_ID:-so-arm101-black}"
N_ACTION_STEPS="${N_ACTION_STEPS:-30}"
DURATION="${DURATION:-60}"

PYTHON="${PYTHON:-$HOME/.local/share/uv/tools/lelab/bin/python}"

"$PYTHON" -m lerobot.scripts.lerobot_rollout \
  --robot.type=so101_follower \
  --robot.port="$PORT" \
  --robot.id="$ROBOT_ID" \
  --robot.cameras="{camera_1: {type: opencv, index_or_path: 34, width: 640, height: 480, fps: 30}, camera_2: {type: opencv, index_or_path: 32, width: 640, height: 480, fps: 30}}" \
  --policy.path="$POLICY" \
  --policy.device=cpu \
  --policy.n_action_steps="$N_ACTION_STEPS" \
  --fps=30 \
  --duration="$DURATION"
