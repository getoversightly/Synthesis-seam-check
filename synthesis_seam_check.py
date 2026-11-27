#!/usr/bin/env python3
"""Deterministic checks for a derived document. Semantic approval is external."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import tempfile
import uuid

ROOT = Path(__file__).resolve().parent
START = '<!-- synthesis-banner:start -->'
END = '<!-- synthesis-banner:end -->'
BANNER = 'DERIVED CACHE: consult the source before acting.'


def read(path):
    return Path(path).read_text(encoding='utf-8')


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--derived', type=Path, default=ROOT / 'examples/derived.md')
    p.add_argument('--canonical', type=Path, action='append', help='Repeat for each source; default: examples/canonical.md')
    p.add_argument('--pointer', action='append', help='Repeat exact banner pointer text; default: canonical.md')
    p.add_argument('--stamp', type=Path, default=ROOT / 'examples/STAMP.txt')
    p.add_argument('--protected-block', type=Path, default=ROOT / 'examples/PROTECTED-BLOCK.md')
    p.add_argument('--state-dir', type=Path, default=ROOT / '.seam-state')
    p.add_argument('--restore-banner', action='store_true', help='Opt in to restoring only a missing or delimited banner')
    modes = p.add_mutually_exclusive_group()
    modes.add_argument('--self-test', action='store_true')
    modes.add_argument('--restore-test', action='store_true')
    return p


def configure(args):
    args.canonical = args.canonical or [ROOT / 'examples/canonical.md']
    args.pointer = args.pointer or ['canonical.md']
    args.stamp_text = read(args.stamp).strip()
    args.protected_text = read(args.protected_block).strip()
    if not args.protected_text or not all(args.pointer):
        raise ValueError('Protected block and pointers must be nonempty')
    if not all(head_checks('# Example\n\n' + args.stamp_text, args).values()):
        raise ValueError('Stamp must contain a valid delimited banner and all pointers')
    return args


def banner_region(text):
    """Accept exactly one delimited banner immediately after the title."""
    lines = text.splitlines(keepends=True)
    if not lines or not lines[0].startswith('# '):
        return None
    offset = len(lines[0])
    while offset < len(text) and text[offset] in '\r\n':
        offset += 1
    if text.count(START) != 1 or text.count(END) != 1 or not text.startswith(START, offset):
        return None
    end = text.find(END, offset) + len(END)
    return (offset, end) if end > offset and end <= 2000 else None


def head_checks(text, args):
    region = banner_region(text)
    banner = text[region[0]:region[1]] if region else ''
    return {'banner': BANNER in banner,
            **{'pointer_' + str(i + 1): value in banner for i, value in enumerate(args.pointer)}}


def deterministic_checks(text, args):
    region = banner_region(text)
    body = text[region[1]:] if region else text
    return {**head_checks(text, args), 'protected_block': args.protected_text in body}


def restore_banner(path, args):
    text = read(path)
    if all(head_checks(text, args).values()):
        return 'not-needed', 'banner intact'
    region = banner_region(text)
    if region:
        candidate = text[:region[0]] + args.stamp_text + text[region[1]:]
    elif START not in text and END not in text and text.startswith('# ') and '\n' in text:
        title, body = text.split('\n', 1)
        candidate = title + '\n\n' + args.stamp_text + '\n' + body
    else:
        return 'held', 'ambiguous structure; file untouched'
    if not all(head_checks(candidate, args).values()):
        return 'held', 'candidate banner invalid; file untouched'
    Path(path).write_text(candidate, encoding='utf-8')
    if read(path) != candidate:
        raise OSError('Banner read-back mismatch')
    return 'restored', 'banner restored and read back; semantic review still required'


def tripwire(previous, current_hash, canonical):
    return bool(previous.get('canon_hashes')) and previous['canon_hashes'] == canonical and previous.get('hash') != current_hash


def self_test(args):
    good = read(args.derived)
    checks = deterministic_checks(good, args)
    cases = {'clean_fixture_passes': all(checks.values())}
    mutations = {
        'banner_removed': good.replace(BANNER, 'Example summary', 1),
        'protected_wording_softened': good.replace(args.protected_text, args.protected_text.replace('must', 'may', 1), 1),
        'pointer_dropped': good.replace(args.pointer[0], 'missing-source.md'),
    }
    for name, text in mutations.items():
        cases[name] = text != good and not all(deterministic_checks(text, args).values())
    old = {'hash': digest(good), 'canon_hashes': {'source': 'a'}}
    cases['unchanged_source_tripwire'] = tripwire(old, digest(good + '\nNew claim.'), {'source': 'a'})
    cases['changed_source_no_tripwire'] = not tripwire(old, digest(good + '\nNew claim.'), {'source': 'b'})
    cases['unchanged_document_no_tripwire'] = not tripwire(old, digest(good), {'source': 'a'})
    print(json.dumps({'self_test': cases, 'all_passed': all(cases.values())}, indent=2))
    return 0 if all(cases.values()) else 1


def restore_test(args):
    good = read(args.derived)
    region = banner_region(good)
    if not region:
        raise ValueError('Restore fixture needs a delimited banner')
    before, after = good[:region[0]], good[region[1]:]
    cases = {}
    with tempfile.TemporaryDirectory(prefix='seam-test-') as tmp:
        path = Path(tmp) / 'copy.md'
        stripped = before + after
        path.write_text(stripped, encoding='utf-8')
        status, _ = restore_banner(path, args)
        restored = read(path)
        restored_region = banner_region(restored)
        cases['stripped_banner_restored'] = status == 'restored' and all(deterministic_checks(restored, args).values())
        cases['body_unchanged'] = bool(restored_region) and restored[restored_region[1]:] == '\n' + stripped.split('\n', 1)[1]
        cases['restoration_idempotent'] = restore_banner(path, args)[0] == 'not-needed' and read(path) == restored
        degraded = good.replace(args.pointer[0], 'missing-source.md')
        path.write_text(degraded, encoding='utf-8')
        cases['degraded_banner_replaced'] = restore_banner(path, args)[0] == 'restored' and read(path) == good
        for name, damaged in [('mangled_title', 'NO TITLE\n' + stripped), ('unclosed_marker', good.replace(END, ''))]:
            path.write_text(damaged, encoding='utf-8')
            cases[name + '_held_untouched'] = restore_banner(path, args)[0] == 'held' and read(path) == damaged
    print(json.dumps({'restore_test': cases, 'all_passed': all(cases.values())}, indent=2))
    return 0 if all(cases.values()) else 1


def run(args):
    text = read(args.derived)
    canonical = {str(p.resolve()): digest(read(p)) for p in args.canonical}
    for p in args.canonical:
        if args.protected_text in read(p):
            break
    else:
        raise ValueError('Protected block must occur verbatim in at least one canonical source')
    args.state_dir.mkdir(parents=True, exist_ok=True)
    state_path = args.state_dir / 'state.json'
    previous = json.loads(read(state_path)) if state_path.exists() else {}
    h = digest(text)
    changed = previous.get('hash') != h or previous.get('canon_hashes') != canonical
    drift = tripwire(previous, h, canonical)
    restore = ('not-needed', 'banner intact')
    if not all(head_checks(text, args).values()):
        restore = restore_banner(args.derived, args) if args.restore_banner else ('held', 'restoration requires --restore-banner')
        text = read(args.derived)
    checks = deterministic_checks(text, args)
    # This package has no semantic approval path. Never mistake observation for verification.
    entry = {'at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'event': 'changed' if changed else 'no-change', 'hash': digest(text),
             'canon_hashes': canonical, 'checks': checks,
             'tripwire_canonical_unchanged': drift or (not changed and previous.get('tripwire_canonical_unchanged', False)),
             'restore': {'status': restore[0], 'detail': restore[1]},
             'deterministic_pass': all(checks.values()), 'pending_semantic_gate': True,
             'verdict': 'HOLD-SEMANTIC' if all(checks.values()) else 'HOLD-DETERMINISTIC'}
    events = args.state_dir / 'events'
    events.mkdir(exist_ok=True)
    (events / (uuid.uuid4().hex + '.json')).write_text(json.dumps(entry, indent=2) + '\n', encoding='utf-8')
    with (args.state_dir / 'ledger.jsonl').open('a', encoding='utf-8') as out:
        out.write(json.dumps(entry) + '\n')
    state_path.write_text(json.dumps(entry, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(entry, indent=2))
    return 2


def main():
    try:
        args = configure(parser().parse_args())
        return self_test(args) if args.self_test else restore_test(args) if args.restore_test else run(args)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({'verdict': 'HOLD-ERROR', 'error': str(error)}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
