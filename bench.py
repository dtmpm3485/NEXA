import sys,subprocess,time,statistics
for name,expected in [('speed',479999278),('count',10000000),('function',2000000),('fib',6765)]:
    programs=sys.argv[1:] or ['./nexa']
    results={p:[] for p in programs}
    for i in range(10):
        for p in programs[::(-1)**i]:
            start=time.perf_counter()
            out=subprocess.check_output([p,'examples/'+name+'.nx'],timeout=10)
            t=(time.perf_counter()-start)*1000
            assert out.strip()==str(expected).encode()
            if i:results[p].append(t)
    print(name,{p:round(statistics.median(ts),3) for p,ts in results.items()},flush=True)
