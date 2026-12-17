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
# Ports and cameras come from ~/.config/so-arm101/devices.env, which holds stable
# /dev/.../by-id paths. ttyACM and video numbers can change after replugging.
# Template: setup/devices.env.example. Override once with PORT=, CAMERA_1=, CAMERA_2=.
set -euo pipefail

POLICY="${POLICY:-magoedev/act_gnomehat-sort-v1}"
# Environment variables win over the device file.
env_camera_1="${CAMERA_1:-}"
env_camera_2="${CAMERA_2:-}"
DEVICES="${DEVICES:-$HOME/.config/so-arm101/devices.env}"
# shellcheck source=/dev/null
if [[ -f "$DEVICES" ]]; then source "$DEVICES"; fi
PORT="${PORT:-${FOLLOWER_PORT:-}}"
CAMERA_1="${env_camera_1:-${CAMERA_1:-}}"  # fixed, from above
CAMERA_2="${env_camera_2:-${CAMERA_2:-}}"  # on the gripper
ROBOT_ID="${ROBOT_ID:-so-arm101-black}"
N_ACTION_STEPS="${N_ACTION_STEPS:-30}"
DURATION="${DURATION:-60}"

PYTHON="${PYTHON:-$HOME/.local/share/uv/tools/lelab/bin/python}"

die() { echo "Error: $*" >&2; exit 1; }

# Stop instead of guessing: with a wrong port the policy would drive the leader arm.
for name in PORT CAMERA_1 CAMERA_2; do
  [[ -n "${!name}" ]] || die "$name is not set. Create $DEVICES from setup/devices.env.example."
done
[[ -e "$PORT" ]] || die "Follower not found: $PORT. Is it plugged in?"
if [[ -n "${LEADER_PORT:-}" && "$(readlink -f "$PORT")" == "$(readlink -f "$LEADER_PORT")" ]]; then
  die "PORT points to the leader arm: $PORT"
fi

# Turn a by-id path, /dev/videoN or plain number into the OpenCV index.
camera_index() {
  local dev="$1"
  if [[ "$dev" =~ ^[0-9]+$ ]]; then dev="/dev/video$dev"; fi
  [[ -e "$dev" ]] || die "Camera not found: $dev"
  dev="$(readlink -f "$dev")"
  [[ "$dev" =~ ^/dev/video([0-9]+)$ ]] || die "Not a camera: $1"
  echo "${BASH_REMATCH[1]}"
}
camera_1_index="$(camera_index "$CAMERA_1")"
camera_2_index="$(camera_index "$CAMERA_2")"
echo "Follower: $(readlink -f "$PORT"), camera_1 (top): $camera_1_index, camera_2 (gripper): $camera_2_index"

"$PYTHON" -m lerobot.scripts.lerobot_rollout \
  --robot.type=so101_follower \
  --robot.port="$PORT" \
  --robot.id="$ROBOT_ID" \
  --robot.cameras="{camera_1: {type: opencv, index_or_path: $camera_1_index, width: 640, height: 480, fps: 30}, camera_2: {type: opencv, index_or_path: $camera_2_index, width: 640, height: 480, fps: 30}}" \
  --policy.path="$POLICY" \
  --policy.device=cpu \
  --policy.n_action_steps="$N_ACTION_STEPS" \
  --fps=30 \
  --duration="$DURATION"
