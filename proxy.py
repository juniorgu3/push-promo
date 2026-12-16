# Draft pages from this folder, everything else straight from the live site
import sys,os,urllib.request
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
root,up,port=sys.argv[1],sys.argv[2],int(sys.argv[3]); C={}
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def out(self,c,t,b):
        try: self.send_response(c); self.send_header('Content-Type',t); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
        except Exception: pass
    def do_GET(self):
        q=self.path.split('?')[0]; f=os.path.join(root,q.strip('/'),'index.html')
        if '?vlogo' not in self.path and os.path.exists(f): return self.out(200,'text/html; charset=utf-8',open(f,'rb').read())
        if 'not-a-page' in q: return self.out(404,'text/html; charset=utf-8',open(os.path.join(root,'404.html'),'rb').read())
        if q.endswith('pushtree-mark.png'): return self.out(200,'image/png',open('pushtree-mark.png','rb').read())
        if q.endswith('permanent-marker.woff2'): return self.out(200,'font/woff2',open('permanent-marker.woff2','rb').read())
        if self.path not in C:
            try:
                r=urllib.request.urlopen(urllib.request.Request(up+self.path,headers={'User-Agent':'Mozilla/5.0'}),timeout=30); C[self.path]=(200,r.headers.get('Content-Type','application/octet-stream'),r.read())
            except Exception as e: return self.out(404,'text/plain',str(e).encode())
        self.out(*C[self.path])
ThreadingHTTPServer(('127.0.0.1',port),H).serve_forever()
