#!/usr/bin/env bash
# Train an ACT policy on Hugging Face Jobs (cloud GPU).
#
# Prerequisites:
#   - LeRobot checkout using Python 3.12 (Python 3.14 crashes, see setup/LEARNINGS.md #2)
#   - `hf auth login` with a write token
#   - payment method / credits on the HF account
#
# Steps rule of thumb: steps ≈ epochs × frames ÷ batch_size (5–10 epochs).
# Here: 29,426 frames, batch 8 → ~3,700 steps/epoch → 40,000 steps ≈ 11 epochs.
#
# a10g-large instead of a10g-small: with image augmentation the 4 vCPUs of
# a10g-small were the bottleneck (1.8 vs 6 steps/s), see setup/LEARNINGS.md #5.
set -euo pipefail

HF_USER="${HF_USER:-magoedev}"
DATASET="${DATASET:-$HF_USER/gnomehat-sort-build-v1}"
POLICY_REPO="${POLICY_REPO:-$HF_USER/act_gnomehat-sort-v1}"
LEROBOT_DIR="${LEROBOT_DIR:-$HOME/Dev/lerobot}"

cd "$LEROBOT_DIR"
uv run lerobot-train \
  --dataset.repo_id="$DATASET" \
  --dataset.image_transforms.enable=true \
  --policy.type=act \
  --policy.repo_id="$POLICY_REPO" \
  --policy.private=true \
  --batch_size=8 \
  --steps=40000 \
  --save_freq=5000 \
  --num_workers=10 \
  --job.target=a10g-large

# Follow / cancel the job:
#   hf jobs logs <job-id>
#   hf jobs cancel <job-id>
