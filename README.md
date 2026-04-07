# DEAD DROP v2.0 — GHOST EDITION
## Encrypted Local Message Vault

**No cloud. No network. No traces. Ever.**

---

## WHAT'S NEW IN v2.0

### Bug Fixes
- **Rich markup crash** — decrypted messages containing `[` / `]` no longer crash the display
- **Empty string glitch** — `glitch_text("")` no longer raises `ValueError`
- **Post-nuke crash** — vault is re-initialised after `NUKE ALL` so subsequent commands don't fail
- **Infinite loop** — composing a message starting with a blank line no longer hangs
- **Ctrl+C handling** — all prompts now catch `KeyboardInterrupt` gracefully
- **Unused imports** removed (`Layout`, `Columns`, `Live`, `Style`, `Text`, `rich.markup` raw import)

### New Features
| Feature | Description |
|---|---|
| 🛡️ Passphrase Strength Meter | Entropy-based score (0–100) with visual bar on every passphrase input |
| 🕵️ Decoy Drops | Set a honeypot passphrase that reveals a fake message; real passphrase reveals real one |
| 📡 Ghost Dashboard | Live animated Rich panel (`[8] GHOST DASH`) showing all drops with real-time countdowns |
| 🔍 Search | Filter drops by alias or tag without decrypting anything |
| ✏️ Rename / Retag | Edit a drop's alias or tag without touching the ciphertext |
| 📦 Export | Bundle all drops into an AES-encrypted `.dmp` file for portability |
| 📥 Import | Restore drops from any `.dmp` bundle into the local vault |

---

## INSTALL

```bash
pip install -r requirements.txt
```

## USAGE

### Interactive Mode
```bash
python dead_drop.py
```

### CLI Subcommands
```bash
python dead_drop.py drop   --alias "GHOST-01" --tag "INTEL"
python dead_drop.py list
python dead_drop.py read   --id 1
python dead_drop.py search --query "INTEL"
python dead_drop.py rename --id 1
python dead_drop.py burn   --id 1
python dead_drop.py ghost          # live dashboard
python dead_drop.py export --file vault.dmp
python dead_drop.py import --file vault.dmp
python dead_drop.py stats
python dead_drop.py purge
python dead_drop.py nuke
```

---

## CRYPTO DETAILS

- **Algorithm:** AES-128-CBC + HMAC-SHA256 via Fernet
- **KDF:** PBKDF2-SHA256, 480,000 iterations
- **Salt:** 16 random bytes per drop (never reused)
- **Storage:** `~/.dead_drop/vault.db` (SQLite, local only)
- **Decoy:** Separate independently encrypted ciphertext stored alongside real one

## OPSEC TIPS

- Share Drop ID and Passphrase through **different channels**
- Use **Burn After Reading** for one-time secrets
- The **Decoy Passphrase** convincingly reveals a fake message to an adversary
- Run `export` regularly to back up your vault off-device

---

Built by speedevs · Telegram: @jesusboy12345 · Discord: speedevs

*Stay ghost.*
