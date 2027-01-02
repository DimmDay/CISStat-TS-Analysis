"""Append the implementation entry to the operator's worklog16 without replacing it.

Precedent: scripts/access_tariffs_page/append_worklog.py (design entry). A missing
journal is never silently created; the append is idempotent by marker; existing
bytes are preserved.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
MARKER = '<!-- ACCESS-TARIFFS-PAGE-20270102-IMPL -->'


def append_worklog(target, entry):
    target, entry = Path(target), Path(entry)
    original = target.read_bytes()  # A missing journal is never silently created.
    try:
        text = original.decode('utf-8-sig')
    except UnicodeError as error:
        raise ValueError('worklog16 must be UTF-8; existing bytes were not changed') from error
    if MARKER in text:
        return False
    addition = entry.read_text(encoding='utf-8')
    if MARKER not in addition:
        raise ValueError('Missing worklog entry marker')
    newline = b'\r\n' if b'\r\n' in original else b'\n'
    data = addition.replace('\r\n', '\n').encode('utf-8').replace(b'\n', newline)
    with target.open('ab') as stream:
        stream.write(newline + newline + data)
    return True


def main():
    changed = append_worklog(
        ROOT / 'worklog/worklog16.md',
        ROOT / 'docs/access_tariffs_page/worklog16_entry_impl.md',
    )
    print(json.dumps({
        'path': 'worklog/worklog16.md',
        'appended': changed,
        'existing_content_preserved': True,
    }))


if __name__ == '__main__':
    main()
