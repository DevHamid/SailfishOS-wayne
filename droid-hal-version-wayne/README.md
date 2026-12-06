# Wayne hardware-adaptation version package

This directory authors the missing **Xiaomi Mi 6X / Wayne** identity wrapper.
It is not a renamed jasmine_sprout package, an RPM artifact, a chosen Sailfish OS
release, or evidence that hardware works.

## Source contract

`rpm/droid-hal-version-wayne.spec` defines only the Android/RPM device and vendor
identities and the human-readable manufacturer/model. Both device names are
`wayne`, both vendor names are `xiaomi`; the config spec uses the same explicit
RPM identities. No optional LED, vibrator, kernel-module or other donor feature
macro is enabled. Leaving a feature macro undefined avoids the helper's
existence-based conditionals; defining it as zero would not disable it.

The wrapper includes `droid-hal-version/droid-hal-version.inc` from
`mer-hybris/droid-hal-version@8f869d7aa4e7d541f14c63afed71589d45939197`.
That checkout is already declared independently at
`hybris/droid-hal-version-wayne/droid-hal-version` in `manifests/wayne.xml`.
There is deliberately no copied helper, fake submodule/gitlink or fabricated
release file in this directory.

The pinned helper declares `droid-hal-version-wayne`, its `-doc` subpackage,
`/etc/hw-release` and the adaptation documentation/package inventory. Its
`Version: 0.0.1` is an adaptation-package default, **not the phone's Sailfish OS
version**; its local release counter is time-derived, and without an OBS project
its flavour is `unknown`. The actual OS identity comes from `sailfish-version`.
Do not override those defaults with a made-up OS release or call the resulting
source a signed/qualified release. The helper's common BuildRequires (including
graphics, audio and sensors) are dependency declarations, not runtime evidence.
Even with optional features undefined, those dependencies still need review
against the intended target before building.

## Publication and staging gate (still blocked)

The currently pinned packaging commit
`5456c55caf1c5fffd141b0f4900c341977becaa2` does **not** contain this wrapper.
Creating it locally clears only the audit's `version-spec` absence check.
`manifest-version` and the unresolved published-version-source item stay blocked;
no source lock, manifest or cache is altered to pretend publication occurred.

After the orchestrator reviews, integrates and explicitly authorizes publication:

1. Publish the real packaging source commit and verify its exact remote contents.
2. Update the packaging source pin and matching immutable probes/cache receipts,
   including this wrapper and the changed config spec, without self-referential
   or invented commit IDs. Retain `reference-only` and `qualified_for_wayne=false`.
3. Stage the spec from that packaging project using a reviewed link such as:

   ```xml
   <linkfile src="droid-hal-version-wayne/rpm"
             dest="hybris/droid-hal-version-wayne/rpm" />
   ```

   Keep the helper checkout separate. Update the audit's placement validation to
   verify the real pinned link and content, rather than silencing `manifest-version`
   with a dummy project. The current audit checks a project at the parent path;
   it does not yet recognize this monorepo link-based version layout.
4. Verify the materialized include path and evaluate the spec with the qualified
   Sailfish target tooling before any separately authorized RPM build. Preserve
   generated identity, dependencies, exact NEVRA, signatures and hashes only from
   real artifacts. Do not populate the rootfs lock from source defaults.

Source-contract tests exercise the authored wrapper and audit delta; they are not
RPM macro expansion, dependency solving, SDK qualification, Android/HAL/rootfs
builds or handset results. This task neither builds nor accesses the phone.
