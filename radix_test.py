"""Cross-check signed conversions against Python for random 64-bit values."""
from pathlib import Path
import random, subprocess as sp,tempfile
rng=random.Random(80)
nums=[0,1,-1,15,16,255,256,2**63-1,-2**63]
nums.extend(rng.randint(-2**63,2**63-1) for _ in range(1000))
src='''repeat 1009 {
    let v = input().int
    print(v.hex,v.oct,v.bin,v.hex.int,v.oct.int,v.bin.int)
}'''
stdin=''.join(str(n)+'\n' for n in nums)
expected=''.join(f'{hex(n)} {oct(n)} {bin(n)} {n} {n} {n}\n' for n in nums)
with tempfile.TemporaryDirectory() as folder:
    p=Path(folder);f=p/'radix.nx';app=p/'app'
    f.write_text(src)
    sp.run(['./nexa','build',f,'-o',app],check=True,timeout=90)
    for cmd in [['./nexa',f],[app]]:
        result=sp.run(cmd,input=stdin,text=True,capture_output=True,check=True,timeout=20)
        assert result.stdout==expected
    print(len(nums),'i64 values passed in both engines')
