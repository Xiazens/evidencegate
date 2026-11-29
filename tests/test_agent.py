import contextlib, json, os, subprocess, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
AGENT=Path(__file__).resolve().parents[1]/'src'/'agent.py'
class Tests(unittest.TestCase):
    @contextlib.contextmanager
    def env(self,answer='{"selected":[0]}',delay=0,installed=True,redirect=False):
        entered=threading.Event(); requests=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*_):pass
            def send_json(self,x):
                b=json.dumps(x).encode();self.send_response(200);self.send_header('Content-Length',str(len(b)));self.end_headers()
                try:self.wfile.write(b)
                except (BrokenPipeError,ConnectionResetError):pass
            def do_GET(self):
                requests.append(self.path)
                if redirect:self.send_response(302);self.send_header('Location','http://example.invalid/');self.end_headers();return
                self.send_json({'models':[{'name':'test:local'}] if installed else []})
            def do_POST(self):
                requests.append(self.path);self.rfile.read(int(self.headers['Content-Length']));entered.set();time.sleep(delay)
                self.send_json({'done':True,'message':{'content':answer}})
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);inbox=root/'in';inbox.mkdir();out=root/'out';(inbox/'source.md').write_text('A paper describes lithium battery testing.\nThe method uses impedance measurements.\n',encoding='utf-8')
                cmd=[sys.executable,str(AGENT),str(inbox),str(out),'--model','test:local','--port',str(server.server_port),'--as-of','2026-11-29']
                yield inbox,out,cmd,entered,requests
        finally:server.shutdown();server.server_close();thread.join()
    def run_case(self,**opts):
        with self.env(**opts) as (_,out,cmd,_,requests):
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=8);return p,json.loads((out/'000.json').read_text()),requests
    def test_selected_exact_excerpt(self):
        p,r,req=self.run_case();self.assertEqual(p.returncode,0);self.assertEqual(r['selected'][0]['text'],'A paper describes lithium battery testing.');self.assertEqual(req,['/api/tags','/api/chat'])
    def test_injected_tool_schema_rejected(self):
        p,r,_=self.run_case(answer='{"selected":[0],"tool":"delete"}');self.assertEqual(p.returncode,2);self.assertEqual(r['selected'],[])
    def test_invalid_ids_rejected(self):
        p,r,_=self.run_case(answer='{"selected":[999]}');self.assertEqual(p.returncode,2);self.assertEqual(r['model_status'],'failed_closed')
    def test_bool_ids_rejected(self):
        p,r,_=self.run_case(answer='{"selected":[true]}');self.assertEqual(p.returncode,2)
    def test_missing_model_no_chat(self):
        p,r,req=self.run_case(installed=False);self.assertEqual(p.returncode,2);self.assertEqual(req,['/api/tags'])
    def test_redirect_blocked(self):
        p,r,req=self.run_case(redirect=True);self.assertEqual(p.returncode,2);self.assertEqual(req,['/api/tags'])
    def test_stop_during_model(self):
        with self.env(delay=4) as (_,out,cmd,entered,requests):
            p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                self.assertTrue(entered.wait(4));start=time.monotonic();(out/'STOP').touch();s,e=p.communicate(timeout=3)
                self.assertEqual(p.returncode,130);self.assertLess(time.monotonic()-start,2);self.assertFalse((out/'000.json').exists());self.assertIn('stopped',s)
            finally:
                if p.poll() is None:p.kill();p.wait()
    def test_deadline_conflict_skips_model(self):
        with self.env() as (i,o,c,_,req):
            (i/'source.md').write_text('Deadline November 1.\nDeadline November 2.\n');p=subprocess.run(c,capture_output=True,timeout=8)
            self.assertEqual(p.returncode,2);self.assertEqual(req,[]);self.assertEqual(len(json.loads((o/'000.json').read_text())['deadline_candidates']),2)
    def test_existing_output_not_overwritten(self):
        with self.env() as (_,o,c,_,req):
            o.mkdir();(o/'000.json').write_text('preserve');p=subprocess.run(c,capture_output=True,timeout=8)
            self.assertNotEqual(p.returncode,0);self.assertEqual((o/'000.json').read_text(),'preserve');self.assertEqual(req,[])
    def test_review_only(self):
        with self.env() as (i,o,c,_,req):
            p=subprocess.run(c[:4],capture_output=True,timeout=8);self.assertEqual(p.returncode,2);self.assertEqual(req,[]);self.assertEqual(json.loads((o/'000.json').read_text())['model_status'],'not_requested')
if __name__=='__main__':unittest.main(verbosity=2)
