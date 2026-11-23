#!/usr/bin/env python3
"""Decode a Rose Tattoo talk file: playtest_talk.py NAME.tlk ... (reads scummvm/TALK.LIB).
Prints each statement with the flags it needs (positive = must be set, negative = must be clear)
and the flags it sets, its reply (opcodes shown as <hex>) and link file."""
import struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import extract_rosetattoo_sprites as x

def decode(data):
    p = 2
    n = data[p]; p += 1
    out = []
    def s16(): 
        nonlocal p; v = struct.unpack_from('<H', data, p)[0]; p += 2; return v
    def sv(): 
        nonlocal p; v = struct.unpack_from('<h', data, p)[0]; p += 2; return v
    def string():
        nonlocal p; ln = s16(); t = data[p:p+max(ln-1,0)]; p += max(ln-1,0) + 1; return t
    for _ in range(n):
        st = string(); rp = string(); lk = string(); vo = string()
        nr, nm = data[p], data[p+1]; p += 2
        req = [sv() for _ in range(nr)]; mod = [sv() for _ in range(nm)]
        side = data[p]; p += 1; quo = s16(); jr = data[p]; p += 1
        out.append(dict(statement=st, reply=rp, link=lk, voice=vo, required=req, modified=mod))
    return out

def script_flags(reply):
    """Flags set by OP_SET_FLAG (0xb5) in a reply script (negative = cleared)."""
    out = []
    for i, c in enumerate(reply[:-2]):
        if c == 181:
            f1 = (reply[i+1] - 1) * 256 + reply[i+2] - 1 - (1 if reply[i+2] == 1 else 0)
            out.append((f1 & 0x3fff) * (-1 if f1 >= 0x4000 else 1))
    return out

if __name__ == "__main__":
    for name in sys.argv[1:]:
        data = x.load_resource(Path("scummvm/TALK.LIB"), name)
        for i, s in enumerate(decode(data)):
            rep = "".join(chr(c) if 32 <= c < 127 else f"<{c:02x}>" for c in s["reply"])
            print(f"{name} #{i+1} req={s['required']} set={s['modified']} scriptflags={script_flags(s['reply'])} link={s['link'].decode('latin1')!r}")
            print("   Q:", s["statement"].decode('latin1')[:100])
            print("   A:", rep[:260])
