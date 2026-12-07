#!/usr/bin/env python3
"""Exercise production Nginx with an isolated upstream; requires local Docker images."""
import subprocess,pathlib,urllib.request,json,tempfile,os
temporary=tempfile.TemporaryDirectory(prefix='cmdi-proxy-test-')
out=pathlib.Path(temporary.name)
config=pathlib.Path(__file__).resolve().with_name('nginx.conf')
def run(*a):return subprocess.check_output(['docker',*a],text=True).strip()
net='cmdi-proxy-test-'+str(os.getpid()); backend=net+'-backend'; gateway=net+'-gateway'
(out/'echo.js').write_text("require('http').createServer((q,s)=>{s.setHeader('Content-Type','application/json');s.end(JSON.stringify({url:q.url}));}).listen(8080,'0.0.0.0');")
paths=['/api/core/bitstreams/handle/11321/966/2025%20Alberski%2C%20Jankowski.pdf','/api/core/bitstreams/handle/11321/387/D%C4%85browska.docx','/api/core/bitstreams/handle/11321/1/a%23b%3Fc%25d.txt?download=true&x=a%20b','/api/core/bitstreams/handle/11321/1019/weryfikacja.txt','/api']
try:
 run('network','create',net)
 run('run','-d','--name',backend,'--network',net,'--network-alias','dspace','-v',str(out/'echo.js')+':/echo.js:ro','node:22.23.4-alpine','node','/echo.js')
 run('run','-d','--name',gateway,'--network',net,'-p','127.0.0.1::8080','-v',str(config)+':/etc/nginx/conf.d/default.conf:ro','nginx:1.30.5-alpine')
 print(run('exec',gateway,'nginx','-t'))
 import time;time.sleep(1)
 port=run('port',gateway,'8080/tcp').rsplit(':',1)[1]
 results=[]
 for p in paths:
  with urllib.request.urlopen('http://127.0.0.1:'+port+p,timeout=10) as r:data=json.load(r)
  assert data['url']=='/server'+p,data
  results.append({'path':p,'upstream':data['url'],'passed':True})
 (out/'proxy-test.json').write_text(json.dumps(results,indent=2));print('PASS',len(results),'encoded path/query tests')
finally:
 for n in [gateway,backend]:subprocess.run(['docker','rm','-f',n],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 subprocess.run(['docker','network','rm',net],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

 temporary.cleanup()
