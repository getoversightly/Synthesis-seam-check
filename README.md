# synthesis-seam-check

Start by watching a seeded defect get caught. No network, account, or installation is needed:

```sh
python3 synthesis_seam_check.py --self-test
```

The test changes an invented rule from “must” to “may”, removes the banner, and drops a source pointer in separate in-memory copies. Expected output includes:

```json
{
  "protected_wording_softened": true,
  "banner_removed": true,
  "pointer_dropped": true
}
```

Here `true` means the test caught the defect. The complete run ends with `"all_passed": true` and exits 0. Tests never alter the fixture. See [recorded test results](TESTS.md).

A summary can quietly weaken a rule while still reading well. This tool checks the seam between a canonical document and its derived summary. It checks a banner at the top, pointers to the source, and the exact presence of a protected block. It also records a longitudinal tripwire when a summary changes while the source hashes stay the same. That is a review signal, not proof that meaning changed.

## Try it

Requires Python 3.8 or newer, standard library only. Run from this directory:

```sh
python3 synthesis_seam_check.py --restore-test
python3 synthesis_banner_check.py
python3 synthesis_seam_check.py
```

The last command intentionally exits **2**, with `HOLD-SEMANTIC` for the clean example. It records an observation, not an approval. Exit 0 is reserved for passing test modes (or a passing standalone banner check); 1 means a test failure or operational error; 2 means hold. Argument errors also exit 2. A banner-only pass does not establish that a document is safe to use.

## Configuration

Defaults resolve relative to the scripts, so invocation works from other directories too. Explicit relative paths resolve from your working directory.

| Argument | Default | Meaning |
| --- | --- | --- |
| `--derived` | `examples/derived.md` | Derived document |
| `--canonical` | `examples/canonical.md` | Source file; repeat for multiple sources |
| `--pointer` | `canonical.md` | Exact text expected inside the banner; repeat as needed |
| `--stamp` | `examples/STAMP.txt` | Complete banner including delimiters |
| `--protected-block` | `examples/PROTECTED-BLOCK.md` | Entire file, stripped of outer whitespace, must occur verbatim in the derived body and a source |
| `--state-dir` | `.seam-state` | Local state, event JSON, and append-only ledger |
| `--restore-banner` | off | Allow narrowly scoped banner repair |

```sh
python3 synthesis_seam_check.py \
  --derived ./notes/summary.md \
  --canonical ./notes/policy.md \
  --pointer policy.md \
  --stamp ./notes/STAMP.txt \
  --protected-block ./notes/PROTECTED-BLOCK.md \
  --state-dir ./local-check-state
```

Set pointers explicitly when changing sources. Pointer text is checked literally, not resolved as a link. Keep one state directory per configuration and one writer at a time. State records the last **observed** hashes, never a last-verified copy. Local runtime records contain configured absolute source paths; keep them private and out of version control.

## Refusal and restoration

The banner must be a single delimited block immediately after a Markdown title, within the first 2,000 characters. With `--restore-banner`, a missing block can be inserted after a clean title, or an intact delimited region can be replaced. No body claims are rewritten. Missing delimiters, duplicate markers, or an unexpected title cause a hold with the file untouched. Successful writes are read back. Back up your documents before enabling repair; writes are not a transactional or concurrent editing system.

An absent protected block fails the deterministic gate. Unreadable inputs or invalid configuration fail closed. Unchanged-file runs recheck the inputs and still hold pending semantic review. Initial baselines also hold. A restored banner never grants approval.

## What this does not prove

Exact text can coexist with a contradictory sentence elsewhere. A pointer can mention the wrong source. Hashes cannot tell whether a change is meaningful. This is a deterministic first leg, not a semantic verifier or enforcement sandbox. The caller must honor the nonzero status before consuming a candidate. The [claim-diff sample](docs/claim-diff.md) describes the separate review leg; no model client, credentials, scheduler, or semantic approval command ships here.

The examples are entirely fictional. The self-test mutation uses their “must” wording; use the bundled fixtures for the documented test modes. Replace the example rule, stamp, and pointers together for your own use. The small standalone banner script is stateless and read-only; the seam script owns longitudinal history.

MIT licensed. Nothing in this repository requires a hosted service.
