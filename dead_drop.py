#!/usr/bin/env python3
"""
DEAD DROP v2.0 — GHOST EDITION
Encrypted local message vault. No network. No cloud. No traces.
"""

import sqlite3, hashlib, json, math, os, sys, time, random, argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.live import Live
from rich.rule import Rule
from rich import box
from rich.align import Align
from rich.markup import escape as rich_escape

def configure_stdio():
    if os.name == "nt":
        os.system("chcp 65001 >NUL")
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except ValueError:
                pass


configure_stdio()
console  = Console()
DB_PATH  = Path.home() / ".dead_drop" / "vault.db"


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

NEON_GREEN  = "bold bright_green"
NEON_CYAN   = "bold bright_cyan"
GHOST_WHITE = "bold white"
GLITCH_CHARS= "▓▒░█▄▀■□▪▫◆◇●○◉◎⊕⊗⊘⊙"

# ── CRYPTO ───────────────────────────────────────────────────────────────────

def derive_key(passphrase: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=480000)
    return base64.urlsafe_b64encode(kdf.derive(passphrase.encode()))

def encrypt_message(message: str, passphrase: str) -> tuple[bytes, bytes]:
    salt = os.urandom(16)
    return Fernet(derive_key(passphrase, salt)).encrypt(message.encode()), salt

def decrypt_message(encrypted: bytes, passphrase: str, salt: bytes) -> str | None:
    try:
        return Fernet(derive_key(passphrase, salt)).decrypt(encrypted).decode()
    except Exception:
        return None

def fingerprint(passphrase: str, salt: bytes) -> str:
    return hashlib.sha256((passphrase + salt.hex()).encode()).hexdigest()[:8].upper()

def passphrase_entropy(p: str) -> float:
    if not p: return 0.0
    freq = {}
    for c in p: freq[c] = freq.get(c, 0) + 1
    n = len(p)
    ent = -sum((f/n)*math.log2(f/n) for f in freq.values())
    classes = sum([any(c.islower() for c in p), any(c.isupper() for c in p),
                   any(c.isdigit() for c in p), any(not c.isalnum() for c in p)])
    return min(100.0, (ent * n * classes) / 4)

def strength_bar(score: float) -> str:
    filled = int(score / 10)
    bar    = "█" * filled + "░" * (10 - filled)
    if   score < 30: color, label = "bright_red",    "WEAK"
    elif score < 60: color, label = "bright_yellow", "FAIR"
    elif score < 80: color, label = "bright_cyan",   "STRONG"
    else:            color, label = "bright_green",  "GHOST-GRADE"
    return f"[{color}]{bar} {label} ({score:.0f}/100)[/]"

# ── DATABASE ─────────────────────────────────────────────────────────────────

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS drops (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            alias        TEXT NOT NULL,
            ciphertext   BLOB NOT NULL,
            salt         BLOB NOT NULL,
            fingerprint  TEXT NOT NULL,
            burn         INTEGER DEFAULT 0,
            expires_at   TEXT,
            created_at   TEXT NOT NULL,
            read_count   INTEGER DEFAULT 0,
            tag          TEXT,
            decoy_cipher BLOB,
            decoy_salt   BLOB,
            decoy_fp     TEXT
        )""")
    conn.commit(); conn.close()

def get_conn():  return sqlite3.connect(DB_PATH)
def ensure_db():
    if not DB_PATH.exists(): init_db()

# ── ART ──────────────────────────────────────────────────────────────────────

BANNER = """\
[bold bright_cyan]
██████╗ ███████╗ █████╗ ██████╗     ██████╗ ██████╗  ██████╗ ██████╗
██╔══██╗██╔════╝██╔══██╗██╔══██╗    ██╔══██╗██╔══██╗██╔═══██╗██╔══██╗
██║  ██║█████╗  ███████║██║  ██║    ██║  ██║██████╔╝██║   ██║██████╔╝
██║  ██║██╔══╝  ██╔══██║██║  ██║    ██║  ██║██╔══██╗██║   ██║██╔═══╝
██████╔╝███████╗██║  ██║██████╔╝    ██████╔╝██║  ██║╚██████╔╝██║
╚═════╝ ╚══════╝╚═╝  ╚═╝╚═════╝     ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ╚═╝[/]"""

def glitch_text(text: str, intensity: int = 3) -> str:
    if not text: return text          # BUG FIX: guard empty string
    out = list(text)
    for _ in range(intensity):
        out[random.randint(0, len(out)-1)] = random.choice(GLITCH_CHARS)
    return "".join(out)

def boot_animation():
    steps = ["INITIALIZING DEAD DROP PROTOCOL...", "LOADING ENCRYPTION MATRICES...",
             "SCANNING FOR SURVEILLANCE...", "PURGING MEMORY RESIDUE...",
             "ANONYMIZING SESSION...", "VAULT UNLOCKED."]
    with console.status("[bold bright_cyan]BOOTING...[/]", spinner="dots"):
        time.sleep(0.35)
    for s in steps:
        console.print(f"[bright_green]>[/] [dim]{s}[/]"); time.sleep(0.10)
    console.print()

def print_banner():
    console.print(BANNER)
    console.print(Align.center("[dim]// AES-256 FERNET  ·  PBKDF2-SHA256 ×480k  ·  LOCAL SQLITE  ·  DECOY DROPS[/]"))
    console.print(Align.center("[dim]// NO NETWORK. NO CLOUD. NO TRACES. EVER.  —  v2.0 GHOST EDITION[/]"))
    console.print()

def fmt_countdown(expires_at: str) -> str:
    try:
        delta = datetime.fromisoformat(expires_at) - utc_now()
        if delta.total_seconds() <= 0: return "[bright_red]EXPIRED[/]"
        h, rem = divmod(int(delta.total_seconds()), 3600); m = rem // 60
        if h > 48: return f"[bright_green]{h}h[/]"
        if h > 6:  return f"[yellow]{h}h {m}m[/]"
        return f"[bright_red]{h}h {m}m[/]"
    except Exception: return "[dim]—[/]"

def parse_id(raw) -> int | None:
    try:    return int(str(raw).lstrip("#"))
    except: return None

def compose_message() -> str:
    """Multi-line input. Blank line to finish. Ctrl+C to abort."""
    console.print("[bright_yellow]COMPOSE MESSAGE[/] [dim](blank line + ENTER to finish · Ctrl+C to abort):[/]")
    lines = []
    try:
        while True:
            line = input()
            if line == "" and lines: break
            if line == "" and not lines: continue   # BUG FIX: don't hang on first blank line
            lines.append(line)
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Aborted.[/]"); return ""
    return "\n".join(lines)

# ── COMMANDS ─────────────────────────────────────────────────────────────────

def cmd_drop(args):
    console.print(Rule("[bold bright_cyan]// NEW DROP[/]")); console.print()
    try:
        alias = getattr(args,"alias",None) or Prompt.ask("[bright_cyan]DROP ALIAS[/] [dim](codename)[/]")
        tag   = getattr(args,"tag",  None) or Prompt.ask("[bright_cyan]TAG[/] [dim](optional)[/]", default="UNCATEGORIZED")
        console.print()
        message = compose_message()
        if not message.strip():
            console.print("[bright_red]✗ EMPTY MESSAGE. ABORTED.[/]"); return

        passphrase = Prompt.ask("\n[bright_cyan]PASSPHRASE[/]", password=True)
        console.print("  Strength: " + strength_bar(passphrase_entropy(passphrase)))
        if Prompt.ask("[bright_cyan]CONFIRM PASSPHRASE[/]", password=True) != passphrase:
            console.print("[bright_red]✗ MISMATCH. ABORTED.[/]"); return

        # Decoy drop
        decoy_cipher = decoy_salt = decoy_fp = None
        if Confirm.ask("\n[bright_yellow]ADD DECOY PASSPHRASE?[/] [dim](honeypot)[/]", default=False):
            dp = Prompt.ask("[bright_yellow]DECOY PASSPHRASE[/]", password=True)
            if dp == passphrase:
                console.print("[bright_red]✗ Must differ from real passphrase. Skipped.[/]")
            else:
                console.print("  Decoy strength: " + strength_bar(passphrase_entropy(dp)))
                console.print()
                console.print("[bright_yellow]COMPOSE DECOY MESSAGE[/] [dim](what the enemy sees):[/]")
                dm = compose_message()
                if dm.strip():
                    decoy_cipher, decoy_salt = encrypt_message(dm, dp)
                    decoy_fp = fingerprint(dp, decoy_salt)

        burn        = Confirm.ask("\n[bright_red]BURN AFTER READING?[/]", default=False)
        expires_str = None
        if Confirm.ask("[bright_yellow]SET EXPIRY?[/]", default=False):
            h = Prompt.ask("[bright_cyan]EXPIRES IN (hours)[/]", default="24")
            try:   expires_str = (utc_now() + timedelta(hours=float(h))).isoformat()
            except ValueError: console.print("[bright_red]Invalid — no expiry set.[/]")
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Aborted.[/]"); return

    with console.status("[bright_cyan]ENCRYPTING...[/]", spinner="bouncingBall"):
        ciphertext, salt = encrypt_message(message, passphrase)
        fp = fingerprint(passphrase, salt); time.sleep(0.25)

    ensure_db()
    conn = get_conn(); c = conn.cursor()
    c.execute(
        "INSERT INTO drops (alias,ciphertext,salt,fingerprint,burn,expires_at,created_at,tag,"
        "decoy_cipher,decoy_salt,decoy_fp) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (alias, ciphertext, salt, fp, int(burn), expires_str,
         utc_now().isoformat(), tag, decoy_cipher, decoy_salt, decoy_fp))
    drop_id = c.lastrowid; conn.commit(); conn.close()

    g = Table.grid(padding=(0,2)); g.add_column(style="dim"); g.add_column(style=NEON_GREEN)
    for k,v in [("DROP ID",f"#{drop_id:04d}"),("ALIAS",alias),("TAG",tag),
                ("FINGERPRINT",fp),("BURN","YES 🔥" if burn else "NO"),
                ("DECOY",f"YES (fp:{decoy_fp})" if decoy_fp else "NO"),
                ("EXPIRES",expires_str or "NEVER"),("SIZE",f"{len(ciphertext):,} bytes")]:
        g.add_row(k,v)
    console.print(); console.print(Panel(g, title="[bright_green]✓ DROP CREATED[/]", border_style="bright_green"))
    console.print("\n[dim]  SHARE DROP ID AND PASSPHRASE THROUGH SEPARATE CHANNELS.[/]")


def cmd_list(args):
    ensure_db()
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT id,alias,fingerprint,burn,expires_at,created_at,read_count,tag,decoy_fp FROM drops ORDER BY id DESC")
    rows = c.fetchall(); conn.close()
    console.print(Rule("[bold bright_cyan]// VAULT MANIFEST[/]")); console.print()
    if not rows:
        console.print(Align.center("[dim]VAULT IS EMPTY.[/]")); return

    t = Table(box=box.SIMPLE_HEAD, border_style="bright_cyan", header_style="bold bright_cyan")
    for col, kw in [("ID",{"style":"dim","width":6}),("ALIAS",{"style":GHOST_WHITE,"min_width":16}),
                    ("TAG",{"style":"bright_yellow","min_width":12}),("FP",{"style":"dim cyan","width":10}),
                    ("🔥",{"width":4}),("🕵",{"width":4}),("READS",{"style":"dim","width":6}),
                    ("STATUS",{"min_width":12}),("CREATED",{"style":"dim","width":17})]:
        t.add_column(col, **kw)
    for id_,alias,fp,burn,expires_at,created_at,reads,tag,decoy_fp in rows:
        status = fmt_countdown(expires_at) if expires_at else "[bright_green]LIVE[/]"
        t.add_row(f"#{id_:04d}",alias,tag or "—",fp,"🔥" if burn else "○","🕵" if decoy_fp else "○",
                  str(reads),status,created_at[:16])
    console.print(t); console.print(f"\n[dim]  {len(rows)} drop(s) in vault.[/]")


def cmd_read(args):
    console.print(Rule("[bold bright_cyan]// RETRIEVE DROP[/]")); console.print()
    raw_id = getattr(args,"id",None) or Prompt.ask("[bright_cyan]DROP ID[/]")
    drop_id = parse_id(raw_id)
    if drop_id is None:
        console.print("[bright_red]✗ INVALID ID.[/]"); return

    ensure_db()
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT * FROM drops WHERE id=?", (drop_id,))
    row = c.fetchone()
    if not row:
        conn.close(); console.print(f"[bright_red]✗ NO DROP #{drop_id:04d}[/]"); return

    (id_,alias,ciphertext,salt,fp,burn,expires_at,created_at,reads,tag,
     decoy_cipher,decoy_salt,decoy_fp) = row

    if expires_at and utc_now() > datetime.fromisoformat(expires_at):
        conn.close(); console.print(f"[bright_red]✗ DROP #{drop_id:04d} EXPIRED.[/]")
        _nuke_drop(drop_id); return

    try:
        passphrase = Prompt.ask("[bright_cyan]PASSPHRASE[/]", password=True)
    except (KeyboardInterrupt, EOFError):
        conn.close(); console.print("\n[dim]Aborted.[/]"); return

    with console.status("[bright_cyan]DECRYPTING...[/]", spinner="bouncingBall"):
        message  = decrypt_message(ciphertext, passphrase, salt)
        is_decoy = False
        # BUG FIX: check decoy only if real decryption failed
        if message is None and decoy_cipher and decoy_salt:
            dm = decrypt_message(decoy_cipher, passphrase, decoy_salt)
            if dm is not None:
                message = dm; is_decoy = True
        time.sleep(0.35)

    if message is None:
        conn.close(); console.print("[bright_red]✗ WRONG PASSPHRASE.[/]"); return

    c.execute("UPDATE drops SET read_count=read_count+1 WHERE id=?", (drop_id,))
    conn.commit(); conn.close()

    header = Table.grid(padding=(0,2))
    header.add_column(style="dim"); header.add_column(style=NEON_CYAN)
    for k,v in [("FROM",alias),("TAG",tag or "—"),("SENT",created_at[:16]),
                ("READS",str(reads+1)),("FP",fp)]:
        header.add_row(k,v)
    if is_decoy: header.add_row("⚠ MODE","[bright_yellow]DECOY CHANNEL[/]")
    console.print(); console.print(header); console.print()

    # BUG FIX: escape Rich markup so brackets in message don't crash
    console.print(Panel(
        rich_escape(message),
        title="[bright_yellow]// DECOY MESSAGE[/]" if is_decoy else "[bright_green]// DECRYPTED MESSAGE[/]",
        subtitle=f"[dim]{len(message)} chars[/]",
        border_style="bright_yellow" if is_decoy else "bright_green",
        padding=(1,2),
    ))
    if burn and not is_decoy:
        console.print(); console.print("[bright_red]⚠  BURN PROTOCOL — DESTROYING DROP...[/]")
        with console.status("[bright_red]INCINERATING...[/]", spinner="bouncingBall"):
            time.sleep(0.6)
        _nuke_drop(drop_id)
        console.print(f"[bright_red]✓ DROP #{drop_id:04d} PURGED.[/]")


def cmd_search(args):
    console.print(Rule("[bold bright_cyan]// SEARCH VAULT[/]")); console.print()
    try:
        query = getattr(args,"query",None) or Prompt.ask("[bright_cyan]SEARCH[/] [dim](alias or tag)[/]")
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Aborted.[/]"); return
    ensure_db()
    conn = get_conn(); c = conn.cursor()
    like = f"%{query}%"
    c.execute("SELECT id,alias,fingerprint,burn,expires_at,created_at,read_count,tag,decoy_fp "
              "FROM drops WHERE alias LIKE ? OR tag LIKE ? ORDER BY id DESC", (like,like))
    rows = c.fetchall(); conn.close()
    if not rows:
        console.print(f"[dim]No matches for '{rich_escape(query)}'.[/]"); return
    t = Table(box=box.SIMPLE_HEAD, border_style="bright_cyan", header_style="bold bright_cyan")
    for col,kw in [("ID",{"style":"dim","width":6}),("ALIAS",{"style":GHOST_WHITE,"min_width":16}),
                   ("TAG",{"style":"bright_yellow","min_width":12}),("FP",{"style":"dim cyan","width":10}),
                   ("🔥",{"width":4}),("STATUS",{"min_width":12})]:
        t.add_column(col,**kw)
    for id_,alias,fp,burn,expires_at,created_at,reads,tag,decoy_fp in rows:
        status = fmt_countdown(expires_at) if expires_at else "[bright_green]LIVE[/]"
        t.add_row(f"#{id_:04d}",alias,tag or "—",fp,"🔥" if burn else "○",status)
    console.print(t); console.print(f"\n[dim]  {len(rows)} match(es).[/]")


def cmd_rename(args):
    console.print(Rule("[bold bright_cyan]// RENAME / RETAG[/]")); console.print()
    try:
        raw_id = getattr(args,"id",None) or Prompt.ask("[bright_cyan]DROP ID[/]")
        drop_id = parse_id(raw_id)
        if drop_id is None:
            console.print("[bright_red]✗ INVALID ID.[/]"); return
        ensure_db()
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT alias,tag FROM drops WHERE id=?", (drop_id,))
        row = c.fetchone()
        if not row:
            conn.close(); console.print(f"[bright_red]✗ DROP #{drop_id:04d} NOT FOUND.[/]"); return
        old_alias, old_tag = row
        console.print(f"  Alias: [bold]{rich_escape(old_alias)}[/]  Tag: [bold]{rich_escape(old_tag or '—')}[/]")
        new_alias = Prompt.ask("[bright_cyan]NEW ALIAS[/]", default=old_alias)
        new_tag   = Prompt.ask("[bright_cyan]NEW TAG[/]",   default=old_tag or "")
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Aborted.[/]"); return
    c.execute("UPDATE drops SET alias=?,tag=? WHERE id=?", (new_alias or old_alias, new_tag or old_tag, drop_id))
    conn.commit(); conn.close()
    console.print(f"[bright_green]✓ DROP #{drop_id:04d} UPDATED.[/]")


def cmd_ghost(args):
    """Live animated Ghost Dashboard with real-time countdowns."""
    ensure_db()

    def build():
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT id,alias,fingerprint,burn,expires_at,created_at,read_count,tag,decoy_fp FROM drops ORDER BY id DESC")
        rows = c.fetchall(); conn.close()
        now_str = utc_now().strftime("%H:%M:%S")
        t = Table(title=f"[bold bright_cyan]// GHOST DASHBOARD  ·  {now_str} UTC[/]",
                  box=box.DOUBLE_EDGE, border_style="bright_cyan",
                  header_style="bold bright_cyan", show_lines=True)
        for col,kw in [("ID",{"style":"dim","width":6}),("ALIAS",{"style":"bold white","min_width":16}),
                       ("TAG",{"style":"bright_yellow","min_width":10}),("FP",{"style":"dim cyan","width":10}),
                       ("🔥",{"width":4}),("🕵",{"width":4}),("READS",{"style":"dim","width":6}),
                       ("TTL / STATUS",{"min_width":14})]:
            t.add_column(col,**kw)
        if not rows:
            t.add_row("[dim]—[/]","[dim]VAULT EMPTY[/]","—","—","—","—","—","—"); return t
        for id_,alias,fp,burn,expires_at,created_at,reads,tag,decoy_fp in rows:
            status = fmt_countdown(expires_at) if expires_at else "[bright_green]∞ LIVE[/]"
            da     = glitch_text(alias, 1) if random.random() < 0.08 else alias
            t.add_row(f"#{id_:04d}",rich_escape(da),rich_escape(tag or "—"),fp,
                      "🔥" if burn else "○","🕵" if decoy_fp else "○",str(reads),status)
        return t

    console.print("[dim]  Ghost Dashboard active. Ctrl+C to exit.[/]\n")
    try:
        with Live(build(), refresh_per_second=2) as live:
            while True: time.sleep(0.5); live.update(build())
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]  // Dashboard closed.[/]")


def cmd_export(args):
    console.print(Rule("[bold bright_cyan]// EXPORT[/]")); console.print()
    ensure_db()
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT * FROM drops ORDER BY id")
    rows = c.fetchall(); conn.close()
    if not rows:
        console.print("[dim]Vault is empty — nothing to export.[/]"); return
    try:
        out = getattr(args,"file",None) or Prompt.ask("[bright_cyan]OUTPUT FILE[/]",
              default=f"dead_drop_{utc_now().strftime('%Y%m%d_%H%M%S')}.dmp")
        pp  = Prompt.ask("[bright_cyan]EXPORT PASSPHRASE[/]", password=True)
        console.print("  Strength: " + strength_bar(passphrase_entropy(pp)))
        if Prompt.ask("[bright_cyan]CONFIRM[/]", password=True) != pp:
            console.print("[bright_red]✗ MISMATCH.[/]"); return
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Aborted.[/]"); return

    payload = []
    for row in rows:
        (id_,alias,ct,salt,fp,burn,exp,created,reads,tag,dc,ds,dfp) = row
        payload.append({"id":id_,"alias":alias,"ciphertext":ct.hex(),"salt":salt.hex(),
                        "fingerprint":fp,"burn":burn,"expires_at":exp,"created_at":created,
                        "read_count":reads,"tag":tag,
                        "decoy_cipher":dc.hex() if dc else None,
                        "decoy_salt":  ds.hex() if ds else None,"decoy_fp":dfp})

    with console.status("[bright_cyan]ENCRYPTING BUNDLE...[/]", spinner="bouncingBall"):
        raw = json.dumps({"drops":payload,"exported_at":utc_now().isoformat()}).encode()
        bc, bs = encrypt_message(raw.decode(), pp)
        Path(out).write_text(json.dumps({"version":2,"salt":bs.hex(),"ciphertext":bc.hex()}))
        time.sleep(0.25)
    console.print(f"\n[bright_green]✓ EXPORTED {len(rows)} DROP(S) → {rich_escape(out)}[/]")
    console.print(f"[dim]  Size: {Path(out).stat().st_size:,} bytes[/]")


def cmd_import(args):
    console.print(Rule("[bold bright_cyan]// IMPORT[/]")); console.print()
    try:
        inp = getattr(args,"file",None) or Prompt.ask("[bright_cyan]BUNDLE FILE[/]")
        if not Path(inp).exists():
            console.print(f"[bright_red]✗ FILE NOT FOUND: {rich_escape(inp)}[/]"); return
        pp = Prompt.ask("[bright_cyan]BUNDLE PASSPHRASE[/]", password=True)
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Aborted.[/]"); return

    with console.status("[bright_cyan]DECRYPTING BUNDLE...[/]", spinner="bouncingBall"):
        try:
            env = json.loads(Path(inp).read_text())
            raw = decrypt_message(bytes.fromhex(env["ciphertext"]), pp, bytes.fromhex(env["salt"]))
        except Exception: raw = None
        time.sleep(0.3)

    if raw is None:
        console.print("[bright_red]✗ DECRYPTION FAILED.[/]"); return

    data  = json.loads(raw); drops = data.get("drops", [])
    ensure_db()
    conn  = get_conn(); c = conn.cursor(); imported = 0
    for d in drops:
        try:
            c.execute("INSERT INTO drops (alias,ciphertext,salt,fingerprint,burn,expires_at,created_at,"
                      "tag,decoy_cipher,decoy_salt,decoy_fp) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                      (d["alias"],bytes.fromhex(d["ciphertext"]),bytes.fromhex(d["salt"]),
                       d["fingerprint"],d["burn"],d["expires_at"],d["created_at"],d["tag"],
                       bytes.fromhex(d["decoy_cipher"]) if d.get("decoy_cipher") else None,
                       bytes.fromhex(d["decoy_salt"])   if d.get("decoy_salt")   else None,
                       d.get("decoy_fp")))
            imported += 1
        except Exception as e:
            console.print(f"[dim]  Skipped '{rich_escape(d.get('alias','?'))}': {e}[/]")
    conn.commit(); conn.close()
    console.print(f"\n[bright_green]✓ IMPORTED {imported}/{len(drops)} DROP(S).[/]")
    console.print(f"[dim]  Exported at: {data.get('exported_at','—')}[/]")


def cmd_burn(args):
    console.print(Rule("[bold bright_red]// BURN DROP[/]")); console.print()
    try:
        raw_id = getattr(args, "id", None) or Prompt.ask("[bright_cyan]DROP ID[/]")
        drop_id = parse_id(raw_id)
        if drop_id is None:
            console.print("[bright_red]INVALID ID.[/]"); return

        ensure_db()
        conn = get_conn(); c = conn.cursor()
        c.execute("SELECT alias,expires_at FROM drops WHERE id=?", (drop_id,))
        row = c.fetchone()
        if not row:
            conn.close(); console.print(f"[bright_red]DROP #{drop_id:04d} NOT FOUND.[/]"); return

        alias, expires_at = row
        console.print(f"  Alias: [bold]{rich_escape(alias)}[/]")
        if expires_at:
            console.print(f"  Status: {fmt_countdown(expires_at)}")
        if not Confirm.ask(f"[bright_red]DESTROY DROP #{drop_id:04d}?[/]", default=False):
            conn.close(); console.print("[dim]Aborted.[/]"); return
        conn.close()
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Aborted.[/]"); return

    with console.status("[bright_red]INCINERATING...[/]", spinner="bouncingBall"):
        time.sleep(0.4)
    _nuke_drop(drop_id)
    console.print(f"[bright_red]DROP #{drop_id:04d} PURGED.[/]")


def cmd_purge_expired(args):
    ensure_db()
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT id,alias FROM drops WHERE expires_at IS NOT NULL AND expires_at < ?",
              (utc_now().isoformat(),))
    rows = c.fetchall()
    if not rows: console.print("[dim]No expired drops.[/]"); conn.close(); return
    for id_,alias in rows:
        c.execute("DELETE FROM drops WHERE id=?", (id_,))
        console.print(f"[bright_red]PURGED[/] #{id_:04d} [dim]{rich_escape(alias)}[/]")
    conn.commit(); conn.close()
    console.print(f"\n[bright_green]✓ {len(rows)} expired drop(s) purged.[/]")


def cmd_stats(args):
    ensure_db()
    conn = get_conn(); c = conn.cursor()
    def q(sql, *p): c.execute(sql,p); return c.fetchone()[0] or 0
    now = utc_now().isoformat()
    stats = [
        ("TOTAL DROPS",    str(q("SELECT COUNT(*) FROM drops"))),
        ("BURN DROPS",     str(q("SELECT COUNT(*) FROM drops WHERE burn=1"))),
        ("DECOY DROPS",    str(q("SELECT COUNT(*) FROM drops WHERE decoy_fp IS NOT NULL"))),
        ("EXPIRING",       str(q("SELECT COUNT(*) FROM drops WHERE expires_at IS NOT NULL AND expires_at>?",now))),
        ("TOTAL READS",    str(q("SELECT SUM(read_count) FROM drops"))),
        ("ENCRYPTED SIZE", f"{q('SELECT SUM(LENGTH(ciphertext)) FROM drops'):,} bytes"),
        ("VAULT PATH",     str(DB_PATH)),
    ]
    conn.close()
    console.print(Rule("[bold bright_cyan]// VAULT STATS[/]")); console.print()
    t = Table.grid(padding=(0,3)); t.add_column(style="dim",min_width=16); t.add_column(style=NEON_CYAN)
    for k,v in stats: t.add_row(k,v)
    console.print(Panel(t, title="[bright_cyan]VAULT INTELLIGENCE[/]", border_style="bright_cyan"))


def cmd_nuke_all(args):
    console.print(Rule("[bold bright_red]// TOTAL VAULT DESTRUCTION[/]")); console.print()
    console.print("[bright_red]⚠  THIS WILL PERMANENTLY DESTROY ALL DROPS. NO RECOVERY.[/]\n")
    try:
        if Prompt.ask("[bright_red]TYPE 'NUKE VAULT' TO CONFIRM[/]") != "NUKE VAULT":
            console.print("[dim]Aborted.[/]"); return
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Aborted.[/]"); return
    with console.status("[bright_red]DETONATING...[/]", spinner="bouncingBall"):
        time.sleep(1.0)
    if DB_PATH.exists(): DB_PATH.unlink()
    init_db()  # BUG FIX: reinit so subsequent commands don't crash mid-session
    console.print("[bright_red]✓ VAULT OBLITERATED.[/]")


def _nuke_drop(drop_id: int):
    ensure_db()
    conn = get_conn(); c = conn.cursor()
    c.execute("DELETE FROM drops WHERE id=?", (drop_id,))
    conn.commit(); conn.close()

# ── MENU ─────────────────────────────────────────────────────────────────────

def interactive_menu():
    boot_animation(); print_banner()
    MENU = [
        ("1","DROP",         "Create a new encrypted drop",         cmd_drop),
        ("2","MANIFEST",     "List all drops (metadata only)",      cmd_list),
        ("3","RETRIEVE",     "Decrypt and read a drop",             cmd_read),
        ("4","SEARCH",       "Search drops by alias / tag",         cmd_search),
        ("5","RENAME",       "Rename or retag a drop",              cmd_rename),
        ("6","BURN",         "Manually destroy a drop",             cmd_burn),
        ("7","PURGE EXPIRED","Delete all expired drops",            cmd_purge_expired),
        ("8","GHOST DASH",   "Live animated vault dashboard",       cmd_ghost),
        ("9","EXPORT",       "Export drops to encrypted .dmp file", cmd_export),
        ("10","IMPORT",      "Import drops from .dmp bundle",       cmd_import),
        ("11","STATS",       "Vault statistics",                    cmd_stats),
        ("12","NUKE ALL",    "Destroy entire vault",                cmd_nuke_all),
        ("Q","QUIT",         "Exit Dead Drop",                      None),
    ]

    class FA:
        alias=tag=id=query=file=None

    while True:
        console.print(); console.print(Rule("[dim]// COMMAND INTERFACE[/]"))
        t = Table(box=box.SIMPLE, show_header=False, border_style="dim")
        t.add_column(style="bright_cyan bold", width=5)
        t.add_column(style="bold white", min_width=14)
        t.add_column(style="dim")
        for key,name,desc,_ in MENU: t.add_row(f"[{key}]",name,desc)
        console.print(t); console.print()

        try:
            choice = Prompt.ask("[bright_cyan]>[/]").strip().upper()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]  // DEAD DROP SESSION CLOSED. STAY GHOST.[/]\n"); break

        m = next((x for x in MENU if x[0]==choice), None)
        if not m: console.print("[bright_red]UNKNOWN COMMAND.[/]"); continue
        if m[0]=="Q":
            console.print("\n[dim]  // DEAD DROP SESSION CLOSED. STAY GHOST.[/]\n"); break
        console.print(); m[3](FA())

# ── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="DEAD DROP v2.0 — Encrypted Local Message Vault")
    sub = ap.add_subparsers(dest="cmd")

    for name,flags in [("drop",[("--alias","-a"),("--tag","-t")]),
                       ("read",[("--id","-i")]),("burn",[("--id","-i")]),
                       ("search",[("--query","-q")]),("rename",[("--id","-i")]),
                       ("export",[("--file","-f")]),("import",[("--file","-f")])]:
        p = sub.add_parser(name)
        for long,short in flags: p.add_argument(long,short)

    for name in ("list","ghost","stats","purge","nuke"):
        sub.add_parser(name)

    args = ap.parse_args(); init_db()

    if not args.cmd:
        interactive_menu(); return

    dispatch = {"drop":cmd_drop,"read":cmd_read,"burn":cmd_burn,"search":cmd_search,
                "rename":cmd_rename,"export":cmd_export,"import":cmd_import,
                "list":cmd_list,"ghost":cmd_ghost,"stats":cmd_stats,
                "purge":cmd_purge_expired,"nuke":cmd_nuke_all}
    fn = dispatch.get(args.cmd)
    if fn:
        print_banner(); fn(args)

if __name__ == "__main__":
    main()
