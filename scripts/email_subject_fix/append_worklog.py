"""Append the email subject fix entry to the operator's worklog16 without replacing it.

PA-10 pattern: marker-guarded append-only helper. A missing journal is never
silently created; an existing marker makes the run a no-op (idempotent).
UTF-8/BOM and CRLF/LF of the original file are preserved.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
MARKER = '<!-- EMAILSUBJECT-BRAND-20261229 -->'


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
        ROOT / 'worklog/worklog16.md', ROOT / 'docs/email_subject_fix/worklog16_entry.md'
    )
    print(json.dumps({'path': 'worklog/worklog16.md', 'appended': changed,
                      'existing_content_preserved': True}))


if __name__ == '__main__':
    main()
