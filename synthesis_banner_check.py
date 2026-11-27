#!/usr/bin/env python3
"""Read-only banner and pointer check; never approves document semantics."""
import json
from synthesis_seam_check import configure, head_checks, parser, read


def main():
    p = parser()
    try:
        args = configure(p.parse_args())
        if args.self_test or args.restore_test or args.restore_banner:
            p.error('Use synthesis_seam_check.py for tests or restoration')
        checks = head_checks(read(args.derived), args)
        print(json.dumps({'checks': checks, 'banner_pass': all(checks.values()),
                          'semantic_approval': False}, indent=2))
        return 0 if all(checks.values()) else 2
    except (OSError, ValueError) as error:
        print(json.dumps({'verdict': 'HOLD-ERROR', 'error': str(error)}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
