"""Smoke-test a locally built owner ZIP without production credentials."""
import argparse
import hashlib
import http.client
import json
from pathlib import Path
import os
import socket
import subprocess
import tempfile
import time
import zipfile
from owner_package import include


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check(package):
    version = subprocess.check_output(['node','-v'], text=True).strip()
    require(version.startswith('v22.'), 'Use Node 22 to match Hostinger')
    with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(package) as z:
        require(len(set(z.namelist())) == len(z.namelist()), 'Duplicate file')
        for name in z.namelist():
            require('..' not in Path(name).parts and
                    (include(name) or name in {'package.json','server.js','hostinger-bootstrap.mjs'}), 'Unexpected file')
        z.extractall(folder)
        rev = json.loads(z.read('package.json'))['revision']
        for command in (['node','server.js'],['node','-e',"require('./server.js')"]):
            with socket.socket() as s:
                s.bind(('127.0.0.1',0))
                port = s.getsockname()[1]
            env = dict(PORT=str(port),PATH=os.environ['PATH'],NN_INDEPENDENT_SCHEDULER='enabled')
            env.update(NN_PUBLIC_ORIGIN='https://invalid.example',NN_OWNER_ORIGIN='https://invalid.example')
            worker = subprocess.Popen(command, cwd=folder, env=env)
            try:
                def request(path, origin=None):
                    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
                    try:
                        if origin:
                            conn.request('POST',path,'check',{'Origin':origin,'Content-Type':'text/plain'})
                        else:
                            conn.request('GET',path)
                        response = conn.getresponse()
                        return response.status,response.headers,response.read()
                    finally:
                        conn.close()
                for attempt in range(100):
                    try:
                        status,_,body = request('/health')
                        break
                    except ConnectionRefusedError:
                        require(worker.poll() is None, 'Startup failed')
                        time.sleep(.05)
                else:
                    raise RuntimeError('Health timeout')
                require(status == 200 and body == b'ok','Health failed')
                status,headers,body = request('/dashboard.html')
                require(status == 200 and b'nn-owner-build' in body,'Dashboard failed')
                print('Dashboard SHA256', hashlib.sha256(body).hexdigest())
                require('noindex' in headers.get('X-Robots-Tag','') and
                        'no-store' in headers.get('Cache-Control',''),'Private headers missing')
                for host in ['explorenextnearby.com','www.explorenextnearby.com','example.org']:
                    origin = 'https://' + host
                    status,headers,_ = request('/check',origin)
                    allowed = host != 'example.org'
                    require(status == (204 if allowed else 403) and
                            headers.get('Access-Control-Allow-Origin') == (origin if allowed else None),host)
            finally:
                worker.terminate()
                worker.wait(timeout=5)
        print('Passed two isolated starts',version,rev)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package')
    check(parser.parse_args().package)
