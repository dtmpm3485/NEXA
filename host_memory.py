"""Linux RSS snapshot while the NEXA process waits for input after a host call."""
import subprocess,tempfile,statistics
from pathlib import Path
def rss(pid):
    for line in Path(f'/proc/{pid}/status').read_text().splitlines():
        if line.startswith('VmRSS:'):return int(line.split()[1])
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'sample.nx'
    src.write_text('import "pkg:discord" as bot say(bot.payload("ok").content) let waiting = input()')
    readings=[]
    for i in range(5):
        with subprocess.Popen(['./nexa',src],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
            assert p.stdout.readline().strip()=='ok'
            kids=[z.parent.name for z in Path("/proc").glob("[0-9]*/status") if any(x.startswith("PPid:") and x.split()[1]==str(p.pid) for x in z.read_text().splitlines())]
            assert len(kids)==1
            readings.append((rss(p.pid),sum(rss(k) for k in kids)))
            p.communicate('\n',timeout=10)
    print('RSS KiB (NEXA, Python)',list(map(statistics.median,zip(*readings))))
