"""Run a bounded localhost-only pilot with an explicit server and model."""
import subprocess as sp,sys,time,urllib.request as url
from pathlib import Path
if __name__=='__main__':
    prefix=sys.argv[3] if len(sys.argv)>3 else 'local'
    quant=sys.argv[4] if len(sys.argv)>4 else 'Q4_K_M'
    with open(prefix+'.log','w') as log, sp.Popen([sys.argv[1],'-m',sys.argv[2],'--host','127.0.0.1','--port','18473','-c','4096','-np','1','-t','5'],stdout=log,stderr=log) as p:
        try:
            for i in range(40):
                if p.poll()!=None:raise RuntimeError('see server.log')
                try:
                    url.urlopen('http://127.0.0.1:18473/health',timeout=1).close()
                    break
                except OSError:time.sleep(.5)
            else:raise TimeoutError()
            cmd=[sys.executable,'-m','veritas']
            sp.run(cmd+['run','--url','http://127.0.0.1:18473','--label',f'Qwen2.5 0.5B Instruct {quant} b13710 CPU 4096','--lengths',sys.argv[5] if len(sys.argv)>5 else '512,2048','--positions','0,50,100','--trials','1','--seed','42','--max-output','32','--timeout','120','-o',prefix+'.jsonl'],check=False,timeout=300)
            sp.run(cmd+['report',prefix+'.jsonl','-o',prefix+'.html'],check=True)
        finally:
            p.terminate()


