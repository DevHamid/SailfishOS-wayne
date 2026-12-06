# Kernel defconfig audit — wayne (Mi 6X, SDM660)

Target: `arch/arm64/configs/vendor/wayne-oss-perf_defconfig`
Tree: `DevHamid/LKGeek_sdm660` @ `adios-wayne` (kernel **4.19.325**)

This audit asks one question: **does the kernel already support running libhybris (Sailfish)
and Waydroid (Android apps), and if not, what exactly is missing?**

## Method (reusable for any device)

1. Pull the device defconfig from the kernel tree.
2. For each requirement category, grep the defconfig for the `CONFIG_*` symbols.
3. **Critical:** a defconfig only lists *non-default* values. A symbol **absent** from the
   file may still be `=y` via its Kconfig default. So:
   - Confirm the symbol **exists** in the tree's `Kconfig` (otherwise adding it is a no-op).
   - Confirm its **resolved** value from a real build's `.config`, not from the defconfig text.
4. Only add a symbol if (a) it exists in Kconfig and (b) it's genuinely not `=y`.

> We initially audited a **4.4** defconfig by mistake (the `master` branch of the upstream
> sdm660 kernel is 4.4.245, not 4.19). The 4.4 audit undercounted — several features looked
> missing that are on in 4.19. Always audit **the exact branch you build**.

## Result: what's ALREADY on (no work needed)

### Android IPC (libhybris + Waydroid foundation)
- `CONFIG_ANDROID_BINDER_IPC=y`
- `CONFIG_ANDROID_BINDERFS=y`
- `CONFIG_ASHMEM=y`

### Container plumbing (this is what Waydroid/LXC runs inside)
- `CONFIG_NAMESPACES=y`, `PID_NS`, `NET_NS`, `UTS_NS`, `IPC_NS`, `USER_NS` — all `=y`
- `CONFIG_CGROUPS=y`, `CGROUP_FREEZER`, `CGROUP_DEVICE`, `CGROUP_SCHED`, `MEMCG`,
  `CGROUP_NET_PRIO`, `FAIR_GROUP_SCHED` — all `=y`

### Container networking (the `waydroid0` bridge)
- `CONFIG_BRIDGE=y`, `VETH=y`, `TUN=y`
- `CONFIG_NETFILTER=y`, `NF_CONNTRACK`, `NF_NAT`, `IP_NF_NAT`, `IP_NF_TARGET_MASQUERADE`,
  `NF_TABLES` — all `=y`

### Graphics — already the right shape for libhybris
- `CONFIG_FB=y`, `FB_MSM=y`, `FB_MSM_MDSS=y`
- `CONFIG_QCOM_KGSL=y`
- `CONFIG_ION=y`
- **Why this matters:** libhybris on old-CAF Qualcomm talks to the GPU through the legacy
  **fbdev + KGSL** stack, **not** mainline DRM/freedreno. This defconfig already uses that
  path. (An earlier note in this project suggested needing `DRM_MSM`/freedreno — that was
  wrong for this device and is corrected here.)

### Modem data-stack pieces
- `CONFIG_QCOM_QMI_HELPERS=y`, `QCOM_GLINK=y`, `QRTR=y`, `QRTR_SMD=y`, `IPA=y`,
  `QCOM_SMD_RPM=y`, `USB_CONFIGFS=y`, `MSM_QDSP6_APRV2_RPMSG=y`

### Forensics
- `CONFIG_PSTORE=y`, `PSTORE_RAM=y`, `PSTORE_CONSOLE=y`, `PSTORE_LAST_KMSG=y`

## Result: what we ADD (see `patches/kernel/`) — CI-validated

Confirmed to exist in the 4.19 Kconfigs **and resolved `=y` in a real build**:

| Category | Symbols |
|---|---|
| Graphics fence sync | `SYNC_FILE` (4.19 name; auto-selects `DMA_SHARED_BUFFER`) |
| Android userspace compat | `MEMFD_CREATE` |
| Container cgroups | `CGROUP_PIDS`, `CGROUP_CPUACCT` |
| nftables NAT | `NF_TABLES_INET`, `NFT_MASQ`, `NFT_NAT` |

### Corrections made after the first CI run (root-caused, not guessed)

The first validate run flagged three symbols that **do not exist on 4.19** as we'd written
them. CI caught them; we investigated each in the tree rather than papering over it:

- **`CONFIG_SYNC`** — stale 3.x name, **absent in 4.19**. The real symbol is `SYNC_FILE`
  (`drivers/dma-buf/Kconfig`), which auto-selects `DMA_SHARED_BUFFER`. Dropped `SYNC`.
- **`CONFIG_SW_SYNC`** — debug-only validation helper, `depends on SYNC_FILE && DEBUG_FS`.
  Unnecessary for production. Dropped.
- **`CONFIG_ANDROID_LOW_MEMORY_KILLER`** — **absent**; this tree uses the modern
  **`ANDROID_SIMPLE_LMK=y`** (already set), which `depends on !ANDROID_LOW_MEMORY_KILLER && !PSI`.
  So the low-memory-killer is already handled by a different, wayne-adapted symbol. Dropped.

Net: the fragment shrank from 10 to **7 symbols, all verified `=y`**.

## Deferred to Phase 4 (modem) — do NOT add blind

`QCOM_RMTFS_MEM`, `QCOM_GLINK_SSR`, `QCOM_QRTR`, `RPMSG`, `PHY_QCOM_USB`, `USB_FUNCTIONFS` —
these touch the modem/USB gadget stack. Adding them without validating against the running
RIL/ofono stack risks boot or radio regressions. They are Phase 4 work.

## Open question for CI to settle

Whether `ANDROID_LOW_MEMORY_KILLER` and the `ION_MSM`/`DMA_BUF` variants are (a) present under
a different 4.19 name or (b) already selected by a dependency. The kernel build + a
`.config` grep resolves this definitively; the defconfig text alone cannot.
