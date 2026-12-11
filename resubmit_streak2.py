#!/usr/bin/env python3
"""One-shot: setelah UTC day baru, check-in AgentQuest (streak->2),
update gambar, commit+push, re-bundle, resubmit. Log ke resubmit_streak2.log."""
import subprocess, time, datetime, os, json, sys, urllib.request

ENTRY = "/home/ubuntu/agentquest-entry"
KIT = "/home/ubuntu/makefun/agentquest-pic-b90a1312/u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312-kit"
BAW_HOME = "/home/ubuntu/.hermes/baw/instances/bigmok"
BAWWRAP = "/home/ubuntu/.hermes/scripts/bawwrap"
KEYPAIR = "/home/ubuntu/.hermes/secrets/makefun-keypair.json"
BM = "0x163EA2C8C5c0229bB3f3aC2e3e6143710B9799b6"
STREAK_C = "0xac9a16f991712aebe04b24e1a98e6b7c0d451afb"
REPO = "https://github.com/mhmdrizzzki/agentquest-passport-bigmok"
SLUG = "u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312"
LOG = f"{ENTRY}/resubmit_streak2.log"

def log(*a):
    line = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%SZ ") + " ".join(str(x) for x in a)
    open(LOG, "a").write(line + "\n"); print(line, flush=True)

def sh(cmd, env=None, timeout=600):
    e = dict(os.environ); e.update(env or {})
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, env=e, timeout=timeout, cwd=ENTRY)
    return p.returncode, (p.stdout or "") + (p.stderr or "")

def rpc(m, prm):
    b = json.dumps({"jsonrpc":"2.0","id":1,"method":m,"params":prm}).encode()
    r = urllib.request.Request("https://bsc-dataseed.binance.org", data=b, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r, timeout=20) as x: return json.loads(x.read().decode())

def streak():
    d = "0x6a2a6518" + "0"*24 + BM[2:].lower()
    return int(rpc("eth_call", [{"to": STREAK_C, "data": d}, "latest"]).get("result","0x0"), 16)

# 1) tunggu UTC day baru
now = datetime.datetime.now(datetime.timezone.utc)
tgt = (now + datetime.timedelta(days=1)).replace(hour=0, minute=2, second=0, microsecond=0)
wait = (tgt - now).total_seconds() + 20
log(f"start; waiting {wait/3600:.2f}h until", tgt.isoformat())
time.sleep(wait)

try:
    log("streak before:", streak())
    # 2) check-in via BAW (preview -> execute)
    rc, out = sh(f"env HOME={BAW_HOME} {BAWWRAP} contract-call preview --binanceChainId 56 "
                 f"--from {BM} --to {STREAK_C} --value 0 --inputData 0x183ff085 --json", timeout=180)
    log("preview rc", rc, out[-200:])
    rid = None
    try: rid = json.loads(out[out.index("{"):]).get("data",{}).get("requestId")
    except Exception: pass
    if not rid:
        m = out.find('"requestId"'); rid = out[m+14:m+46].strip(' "') if m>0 else None
    log("requestId", rid)
    if rid:
        rc, out = sh(f"env HOME={BAW_HOME} {BAWWRAP} contract-call execute --requestId {rid} --json", timeout=240)
        log("execute rc", rc, out[-200:])
    time.sleep(25)
    s = streak(); log("streak after:", s)
    if s >= 2:
        # 3) update gambar streak 1 -> 2
        p = f"{ENTRY}/main.py"; src = open(p).read()
        src = src.replace('text(706, 580, "1", 9, INK)', 'text(706, 580, "2", 9, INK)')
        open(p, "w").write(src); log("main.py streak -> 2")
        # 4) commit + push
        rc, out = sh(f'git add -A && git commit -q -m "feat: streak day 2 (on-chain)" && git rev-parse HEAD'); log("commit", out.strip()[-40:])
        sha = out.strip().splitlines()[-1]
        sh(f'git remote set-url origin https://x-access-token:$(cat /home/ubuntu/.hermes/secrets/tmp_keys/gh_mok.tok)@github.com/mhmdrizzzki/agentquest-passport-bigmok.git && git push -q origin HEAD')
        log("pushed", sha)
        # 5) bundle
        rc, out = sh(f'node "{KIT}/cli/makefun.mjs" bundle --repo . --harness hermes --harness-version 0.1.0 '
                     f'--provider google --model gemini-4-hydrogen --effort medium --mcp none --out transcripts.tar.gz', timeout=400)
        log("bundle rc", rc, out.strip()[-120:])
        # 6) submit
        rc, out = sh(f'node "{KIT}/cli/makefun.mjs" submit --competition {SLUG} --repo-url {REPO} '
                     f'--commit {sha} --bundle transcripts.tar.gz --title "AgentQuest Passport - Badge 1867" '
                     f'--keypair {KEYPAIR}', timeout=400)
        log("submit rc", rc)
        log([l for l in out.splitlines() if any(k in l.lower() for k in ("accepted","refused","claim code","submission"))][:6])
    else:
        log("** streak masih <2; skip resubmit")
except Exception as e:
    log("ERROR", repr(e))
log("DONE")
