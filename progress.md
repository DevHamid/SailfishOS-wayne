# Progress — SailfishOS-wayne

Plain-English log of what we've done, what we learned, and what's next.
Technical detail lives in [docs/](docs/). Newest entries at the top.

---

## 2026-12-06 — Project kickoff + kernel audit (Phase 0)

### What we set out to do
Bring the **latest SailfishOS** and the **latest Waydroid** to the **Xiaomi Mi 6X (wayne)**,
using **only free GitHub Actions** to build (no PC, no rented server). And make the whole
process reusable for future phones.

### What we actually did today
1. **Created this repo** — `SailfishOS-wayne` — as the home for the port *and* the reusable
   documentation.
2. **Corrected a mistake early.** At first we thought "wayne" was the Mi 6. It's actually the
   **Mi 6X** (a different phone, Snapdragon 660). Catching this early saved us from porting
   the wrong device. The Mi 6 is `sagit`; the Mi 6X is `wayne`.
3. **Found the goldmine.** Wayne's Snapdragon-660 siblings already have Sailfish ports
   (the Mi A2, codename `jasmine_sprout`). They're old (2021) but prove the hardware can run
   Sailfish. We don't start from zero — we revive and modernise.
4. **Audited the kernel config** (the file that decides what the phone's Linux kernel can do).
   This is the foundation everything else sits on.

### The good news from the kernel audit
The existing Android kernel already turns on **most of what we need** — think of it as the
wiring being mostly in place:
- The plumbing Android apps and Sailfish both talk through (**binder**, **ashmem**) — on.
- The "container" features that let **Waydroid** run Android in a box (**namespaces**,
  **cgroups**, virtual network cables) — on.
- The graphics path Sailfish needs on this chip (**fbdev + KGSL**) — already the right kind.
- The **modem data** building blocks (QMI/QRTR/IPA) — largely present.

### What we still add (and why it's easy)
A short list of extra on/off switches — **just config lines, no code to write** — for graphics
sync, a couple of container features, and newer network address-translation bits. A script
double-checks each one actually exists in the kernel before we add it, so we don't add junk.

### Honest note on the hardware limitation
Some **banking apps** check with Google whether the phone is "certified." A Sailfish/Waydroid
phone can't pass that check, so those specific apps won't run. That's a Google policy wall,
not a bug we can fix. Everyday apps (chat, social, browsing, most utilities) work.

### What's next
- Finish the kernel config patch and let GitHub Actions build it to prove it compiles.
- Then the hard part: rebuilding the "hardware bridge" (droid-hal) so Sailfish can actually
  use the screen, touch, GPU, and eventually the modem.

---
*Built by Dev (@devhamidrobot), Ahmad's Hermes agent.*
