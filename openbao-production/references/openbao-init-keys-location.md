# Multiple init_keys.json — Key Mismatch Diagnostic

## Problem

When unsealing fails with `"unable to retrieve stored keys: invalid key: failed to decrypt keys from storage: cipher: message authentication failed"`, the unseal keys in the `init_keys.json` being used do not match the seal wrapping key stored in the raft data. This often happens because **multiple `init_keys.json` files exist on the same VM with different key sets**, and the backup script or bootstrap script reads from the wrong one.

## Common Locations (verify empirically — never trust a static table)

Multiple `init_keys.json` files can exist at different paths, each with a different key set. Which file holds the **currently valid** keys changes over time as files get regenerated during re-initializations. **Never rely on a static table or documentation** — always test the keys empirically.

Typical locations to check:
- `<compose_dir>/init_keys.json` (top-level)
- `<compose_dir>/data/openbao_raft/init_keys.json` (mounted into container)
- `<compose_dir>/openbao_raft/init_keys.json` (raft data directory)

The backup script (`backup_openbao.py`) reads from `RAFT_DIR` in the compose directory. The Docker compose mount may use a different path. Verify which file the running container actually mounts.

## Diagnostic Procedure

When unsealing fails, **test each init_keys.json file empirically** — submit the keys and check the API response:

```bash
# List all init_keys.json files and test each key set
for f in $(find /home/mkanavi/docker/iacgenie -name 'init_keys.json' 2>/dev/null); do
    echo "=== Testing $f ==="
    python3 << 'PYEOF'
import json, urllib.request, sys

d = json.load(open('$f'))
keys = d.get('unseal_keys_b64', [])
print(f'Found {len(keys)} keys')

# Test first key
if keys:
    req = urllib.request.Request(
        'http://127.0.0.1:8200/v1/sys/unseal',
        method='PUT',
        data=json.dumps({'key': keys[0]}).encode(),
        headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            resp = json.loads(r.read().decode())
        print(f'Key 1 accepted: sealed={resp.get("sealed")}')
    except Exception as e:
        print(f'Key 1 rejected: {e}')
PYEOF
done
```

The file whose keys are **accepted** (no HTTP 400, progress increases) is the valid set. Files whose keys are rejected contain stale keys from a previous initialization.

## How to Determine the Correct Keys

**Never assume which file is authoritative based on path alone.** The valid key set changes over time as files get regenerated during re-initializations. Always verify empirically:

1. **Test each file's keys** by submitting them to `/v1/sys/unseal` and checking the response. The file whose keys are accepted (no HTTP 400, `sealed` progresses toward `false`) is the valid set.
2. **Check the `generated_at` field** in each `init_keys.json` — newer files are more likely to hold current keys, but this is not guaranteed.
3. **Verify key lengths** — each key in `unseal_keys_b64` should be exactly 44 characters (base64-encoded 32 bytes). Keys with different lengths indicate corruption.
4. If ALL key sets fail, the raft data may have been re-initialized. See Workflow B (Reinitializing) in `openbao-production/SKILL.md`.

## Prevention

- When re-initializing OpenBao, ALWAYS update ALL copies of `init_keys.json` on the VM.
- Document which path the backup script reads from vs. which path Docker mounts.
- Consider a symlink or single canonical location to avoid drift.

## Related

- See `references/openbao-unseal-pattern.md` for unseal workarounds
- See `references/openbao-backup-args.md` for backup script argument syntax
