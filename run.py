"""Start the local PSE Companion. All persistent files remain in this project."""
import argparse
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'.runtime'/'python'))


def main():
    parser=argparse.ArgumentParser(description='PSE Companion')
    parser.add_argument('--host',default='127.0.0.1')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--no-demo',action='store_true')
    args=parser.parse_args()
    if args.host not in ('127.0.0.1','localhost') and os.environ.get('PSE_ALLOW_REMOTE')!='1':
        parser.error('Shared hosting requires PSE_ALLOW_REMOTE=1 and an internal HTTPS reverse proxy')
    if args.no_demo:os.environ['PSE_DEMO']='0'
    from pse.service import PSEService
    from pse.seed import seed_service
    from pse.server import make_server
    service=PSEService(ROOT/'data',seed=False)
    seed_service(service,demo=not args.no_demo)
    server=make_server(service,args.host,args.port)
    print(f'PSE Companion: http://{args.host}:{server.server_address[1]}',flush=True)
    print('Local sign-in details: data/local-credentials.txt',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()


if __name__=='__main__':main()
