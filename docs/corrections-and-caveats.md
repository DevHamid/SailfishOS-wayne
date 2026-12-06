# Corrections & caveats — read before the technical plan

These are findings from the deep research pass that **correct earlier assumptions** in this
project. They are kept in one place so nobody acts on a wrong premise.

---

## 1. The Mi A2 (jasmine_sprout) Sailfish preview is NON-BOOTING — not a proven baseline

Earlier notes cited the archived **Mi A2 hybris-17.1** port as "a working prior art baseline."
The research pass found the opposite: that build's own release notes list it as **non-booting
at the Android 10 release**, and its documented failures centre on Bluetooth, recording,
display and touch.

**What this means:**
- The Mi A2 port is an **implementation reference** (repo layout, config keys, plugin choices)
  — **not** proof that sdm660 Sailfish reached a usable state.
- We must **not** assume "the sibling already works, so we just modernise." The droid-hal
  bring-up is genuine greenfield work, not a revival of a known-good base.
- Treat every sdm660 "it worked" claim as needing re-verification on our exact BSP.

## 2. wayne is (likely) A-only — do NOT copy A/B dual-boot from the Mi A2

Earlier discussion assumed we could dual-boot Sailfish/Android via A/B slots the way the Mi A2
port does. The research pass flags that **wayne is an A-only device** (single system slot), so
the Mi A2's slot-switching install procedure **must not be copied**.

**What this means:**
- The install path is **switchroot on `/data`** (Sailfish rootfs in `/data/.stowaways/...`
  alongside Android), **not** A/B slot flashing.
- Consequence for the user: running Sailfish and Android side-by-side is more like a
  **manual switch**, and there is less safety margin than a true two-slot device. Backups
  before any repartition/resize are mandatory.
- Verify the actual partition layout on the real device before Phase 1 — do not assume.

## 3. Banking apps / Google Play Integrity — a hard external wall

Restated because it keeps coming up: apps that enforce **hardware-backed Play Integrity**
cannot be made dependable through any in-container configuration (Waydroid **or** Jolla's
AppSupport). This is a Google policy/attestation boundary, not a tunable. Everyday apps
(chat, social, browsing, most utilities) are fine.

## 4. "Latest Sailfish" has no single hybris version

There is **no one "SFOS 5 hybris"**. Each SFOS release pairs with a range of Android bases and
hybris versions. The plan therefore picks a **version tuple** (verified SFOS 5.2.0.22 +
Waydroid 1.6.3) and records a compatibility contract, rather than assuming "latest" is one
thing. See `docs/technical-plan.md` §1.1–1.2.

---

### Net effect on the roadmap

These corrections make Phases 1–4 **harder and more open-ended than the original framing**,
not easier:
- No proven baseline to lean on (correction 1).
- No A/B safety net; switchroot install instead (correction 2).
- Modem (Phase 4) remains the highest-risk, potentially open-ended blocker, with native
  IMS/VoLTE the most likely to stall.

Phase 0 (kernel config) is **complete and CI-verified** and is unaffected by these — the kernel
foundation work stands on its own evidence.
