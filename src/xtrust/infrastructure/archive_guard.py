"""Bounded ZIP inspection; deliberately does not extract untrusted archives."""
import re
import stat
import zipfile
from pathlib import PurePosixPath


def inspect_zip(path, *, max_entries=2048, max_bytes=256*1024*1024, max_ratio=200):
    if min(max_entries, max_bytes, max_ratio) <= 0:
        raise ValueError('Invalid archive limits')
    seen = set()
    total = 0
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries) > max_entries:
            raise ValueError('Too many archive entries')
        for entry in entries:
            name = entry.orig_filename
            parts = name.rstrip('/').split('/')
            if ('\\' in name or any(not p or p in ('.', '..') or p.endswith((' ', '.')) or
                    re.search(r'[<>:"|?*\x00-\x1f]', p) or
                    p.split('.')[0].upper() in {'CON','PRN','AUX','NUL', *('COM'+str(i) for i in range(1,10)), *('LPT'+str(i) for i in range(1,10))}
                    for p in parts) or PurePosixPath(name).is_absolute()):
                raise ValueError('Unsafe archive path')
            key = '/'.join(parts).casefold()
            if key in seen:
                raise ValueError('Duplicate archive path')
            seen.add(key)
            kind = stat.S_IFMT(entry.external_attr >> 16)
            if kind not in (0, stat.S_IFREG, stat.S_IFDIR) or entry.flag_bits & 1:
                raise ValueError('Unsupported archive entry')
            total += entry.file_size
            if total > max_bytes or entry.file_size > max_ratio * max(1, entry.compress_size):
                raise ValueError('Archive expansion limit exceeded')
        return len(entries), total
