#!/usr/bin/env python3
"""Retain Ubuntu's static rescue configuration, enabling raw filesystem probes."""
import argparse
from pathlib import Path
import re

REQUIRED = ('STATIC', 'LOGIN', 'MKPASSWD', 'FEATURE_SHADOWPASSWDS',
            'USE_BB_CRYPT', 'FEATURE_VOLUMEID_EXT', 'FEATURE_VOLUMEID_F2FS')
OVERRIDES = ('BLKID', 'FEATURE_BLKID_TYPE', 'MOUNTPOINT')


def rescue_config(text):
    for symbol in REQUIRED:
        if f'CONFIG_{symbol}=y' not in text.splitlines():
            raise ValueError(f'Ubuntu rescue requirement disabled: CONFIG_{symbol}')
    for symbol in OVERRIDES:
        pattern = rf'^(?:# CONFIG_{symbol} is not set|CONFIG_{symbol}=[yn])$'
        if len(re.findall(pattern, text, re.M)) != 1:
            raise ValueError(f'Missing/ambiguous Ubuntu config: CONFIG_{symbol}')
        text = re.sub(pattern, f'CONFIG_{symbol}=y', text, flags=re.M)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    base = args.source / 'debian/config/pkg/static'
    (args.source / '.config').write_text(rescue_config(base.read_text()))


if __name__ == '__main__':
    main()
