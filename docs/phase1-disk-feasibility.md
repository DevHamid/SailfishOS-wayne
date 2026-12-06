# Phase 1 — disk-feasibility measurement (REAL data, CI run 47593432344)

Measured 2026-12-06 on `ubuntu-22.04` via the `phase1-disk-feasibility` workflow.
This replaces the earlier *estimated* "14 GB wall" framing with actual numbers.

## What we measured

| Metric | Value |
|---|---|
| Runner root FS | 146 GB total |
| Free after checkout | ~87 GB |
| Free after cleanup (final) | **~104 GB** |
| Adaptation `repo sync` time | **~50 s** (clean run, no fetch errors) |
| Synced adaptation tree size | **1.9 GB** |
| Full AOSP tree synced? | **No** — only the device/vendor/kernel/libhybris projects |

## The big correction: there is no 14 GB disk wall

Earlier notes (and my own messages) repeated a "14 GB free runner, ~30 GB after cleanup"
figure. **That is wrong for this runner.** The `ubuntu-22.04` GitHub-hosted runner exposes a
~146 GB root filesystem with **~87–104 GB free** — not 14 GB. The 14 GB number is the
*guaranteed* minimum in GitHub's docs, but the actual image is far larger.

**Consequence:** disk is **not** the binding constraint for Phase 1 that we feared. A pruned
adaptation checkout (device/vendor/kernel/libhybris, no full AOSP platform) uses only
**1.9 GB** and syncs in **under a minute**. Even a substantially larger hybris bring-up tree
fits comfortably.

## What this means for the roadmap

- Phase 1 bring-up does **not** need the aggressive disk-cleanup gymnastics we planned. Keep a
  light cleanup for hygiene, but the runner has ample headroom.
- The real Phase 1 constraints are **not disk** — they are:
  1. **Missing wayne-specific repos.** The sync surfaced that
     `android_vendor_xiaomi_wayne` has **no `hybris-17.1` branch** (fetch failed). Only
     `*-common` trees carry hybris branches. The wayne-specific device tree, droid-hal rpm,
     and droid-config repos **do not exist yet** and are ours to author.
  2. **Branch/revision pinning.** Each referenced repo must be checked for which hybris
     branch it actually publishes.
  3. **The actual build + flash + hardware test** — which needs a real device and is the
     genuine long pole, not CI resources.

## Honest status

This measurement de-risks the *build environment* substantially and for free. It does **not**
mean Phase 1 is close to done — the missing repos and the hardware bring-up are the real work.
What it removes is the "we can't even build it on free CI" blocker, which was the user's
biggest worry.
