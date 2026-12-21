"""Bounded ZIP inspection; deliberately does not extract untrusted archives."""
import re
import os
import stat
import zipfile
from pathlib import PurePosixPath


def inspect_zip(path, *, max_entries=2048, max_bytes=256*1024*1024, max_ratio=200, max_archive_bytes=256*1024*1024, verify_payload=False):
    if any(type(v) is not int or v <= 0 for v in (max_entries, max_bytes, max_ratio, max_archive_bytes)):
        raise ValueError("Invalid archive limits")
    if hasattr(path, "seek"):
        original = path.tell()
        try:
            path.seek(0, os.SEEK_END)
            archive_size = path.tell()
        finally:
            path.seek(original)
    else:
        archive_size = os.stat(path).st_size
    if archive_size > max_archive_bytes:
        raise ValueError('Compressed archive size limit exceeded')
    seen = {}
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
            is_dir = entry.is_dir()
            # Reject file/directory prefix conflicts in either entry order.
            prefixes = ['/'.join(parts[:i]).casefold() for i in range(1, len(parts))]
            if any(prefix in seen and not seen[prefix] for prefix in prefixes):
                raise ValueError('Archive file used as directory')
            if not is_dir and any(existing.startswith(key + '/') for existing in seen):
                raise ValueError('Archive file shadows directory')
            seen[key] = is_dir
            kind = stat.S_IFMT(entry.external_attr >> 16)
            if (kind not in (0, stat.S_IFREG, stat.S_IFDIR) or entry.flag_bits & 1
                    or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                raise ValueError('Unsupported archive entry')
            if (is_dir and (entry.file_size or kind == stat.S_IFREG)) or (not is_dir and kind == stat.S_IFDIR):
                raise ValueError('Inconsistent archive entry type')
            total += entry.file_size
            if total > max_bytes or entry.file_size > max_ratio * max(1, entry.compress_size):
                raise ValueError('Archive expansion limit exceeded')
        if verify_payload:
            actual_total = 0
            for entry in entries:
                count = 0
                with archive.open(entry) as stream:
                    while chunk := stream.read(65536):
                        count += len(chunk)
                        actual_total += len(chunk)
                        if count > entry.file_size or actual_total > max_bytes:
                            raise ValueError("Archive payload exceeds declared limits")
                if count != entry.file_size:
                    raise ValueError("Archive payload size mismatch")
        return len(entries), total
