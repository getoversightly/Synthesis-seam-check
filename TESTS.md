# Test record

Executed against the bundled synthetic fixtures on 2026-11-24 using 3.15.2.

## `--self-test`

Exit: 0

```json
{
  "self_test": {
    "clean_fixture_passes": true,
    "banner_removed": true,
    "protected_wording_softened": true,
    "pointer_dropped": true,
    "unchanged_source_tripwire": true,
    "changed_source_no_tripwire": true,
    "unchanged_document_no_tripwire": true
  },
  "all_passed": true
}
```

## `--restore-test`

Exit: 0

```json
{
  "restore_test": {
    "stripped_banner_restored": true,
    "body_unchanged": true,
    "restoration_idempotent": true,
    "degraded_banner_replaced": true,
    "mangled_title_held_untouched": true,
    "unclosed_marker_held_untouched": true
  },
  "all_passed": true
}
```

## Integration

Clean baseline and unchanged repeat both exit 2 with `HOLD-SEMANTIC`. Pending review persists. Runtime state was confined to a temporary directory.

Standalone banner check: exit 0, all banner and pointer checks true.

Additional integration checks passed: repeated deterministic failures remain held; the unchanged-source tripwire persists on an unchanged repeat; opt-in banner repair preserves the fixture and remains held; source-only changes trigger review; a source missing the protected rule fails closed with exit 1.
