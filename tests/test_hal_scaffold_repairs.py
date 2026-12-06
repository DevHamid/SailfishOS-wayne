"""Structural regressions only: no Android/HAL build or device qualification."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def active(relative):
    return "\n".join(line.split("#", 1)[0] for line in
                     (ROOT / relative).read_text().splitlines())


def test_installer_macro_is_entirely_undefined():
    spec = active("droid-hal-wayne/droid-hal-wayne.spec")
    assert not re.search(r"^\s*%(?:define|global)\s+installable_zip\b", spec, re.M)


def test_product_inheritance_does_not_parse_boardconfig_or_rpm_specs():
    for relative in ("device/xiaomi/wayne/device.mk", "device/xiaomi/wayne/wayne.mk"):
        text = active(relative)
        assert not re.search(r"inherit-product[^\n]*(?:BoardConfig\.mk|\.spec)", text), relative
    assert "$(call inherit-product, device/xiaomi/wayne/device.mk)" in active("device/xiaomi/wayne/wayne.mk")


def test_product_copy_sources_are_real_files_not_missing_module_directory():
    text = active("device/xiaomi/wayne/device.mk") + "\n" + active("device/xiaomi/wayne/wayne.mk")
    copies = re.findall(r"(device/xiaomi/wayne/[^\s:]+):[^\s]+", text)
    assert copies
    for source in copies:
        assert (ROOT / source).is_file(), source
    assert "kernel-modules:root/lib/modules" not in text


def test_kernel_source_is_workspace_path_without_changing_selected_branch_or_config():
    board = active("device/xiaomi/wayne/BoardConfig.mk")
    values = dict(re.findall(r"^\s*(TARGET_KERNEL_\w+)\s*:?=\s*(\S+)", board, re.M))
    assert values["TARGET_KERNEL_SOURCE"] == "kernel/xiaomi/sdm660"
    assert values["TARGET_KERNEL_BRANCH"] == "adios-wayne"
    assert values["TARGET_KERNEL_CONFIG"] == "vendor/wayne-oss-perf_defconfig"
