import sys,subprocess as sp,struct
sys.path.insert(0,'tools')
from worker import encode
p=sp.Popen([sys.executable,'-I','tools/worker.py','pipes'],stdin=sp.PIPE,stdout=sp.PIPE)
for op,args,value in [('stats.mean',[[1,2,3]],2),('strings.upper',['nexa'],'NEXA'),('json.parse',['[1,2]'],[1,2])]:
    b=encode(op)+encode(args)
    p.stdin.write(struct.pack('=I',len(b))+b);p.stdin.flush()
    n=struct.unpack('=I',p.stdout.read(4))[0]
    assert p.stdout.read(n)==encode(value)
p.stdin.close()
assert p.wait(timeout=5)==0
print('Worker pipe test passed')
