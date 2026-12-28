"""Check package integrity and media. Run from the unpacked project with Python 3.11."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import struct
import subprocess
import zlib

root = Path(__file__).resolve().parent
def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def verify_png(path, frame=False):
    data=path.read_bytes()
    need(data[:8] == b'\x89PNG\r\n\x1a\n',str(path))
    i=8
    saw_data=False
    while i < len(data):
        n,tag=struct.unpack('>I4s',data[i:i+8])
        chunk=data[i+8:i+8+n]
        need(zlib.crc32(tag+chunk)==int.from_bytes(data[i+8+n:i+12+n],'big'),'PNG CRC '+path.name)
        need(tag not in (b'iTXt',b'eXIf',b'tEXt',b'zTXt'),'metadata '+path.name)
        if i==8:
            need(tag==b'IHDR','header '+path.name)
            if frame:
                need(struct.unpack('>IIBB',chunk[:10])==(1280,720,16,2),'format '+path.name)
        if tag==b'IDAT':
            saw_data=True
        i+=12+n
    need(saw_data and i==len(data) and tag==b'IEND','end '+path.name)

def verify_video(movie,width,height):
    cmd=['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(root/movie)]
    tracks=json.loads(subprocess.check_output(cmd))['streams']
    need(len(tracks)==1, movie)
    v=tracks[0]
    need((v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['avg_frame_rate'],v['nb_read_frames'],float(v['duration']))==
         ('h264',width,height,'yuv420p','24/1','96',4.0),movie)
    print('PASS',Path(movie).name,width,height,'24 fps, 96 frames, 4 s, silent')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--video',action='store_true',help='Require FFprobe and decode both MP4s')
    opts=parser.parse_args()
    meta=json.loads((root/'manifest.json').read_text(encoding='utf8'))
    rows=meta['files']
    need(len(rows)==len({i['path'] for i in rows}), 'duplicate entry')
    for rec in rows:
        rel=PurePosixPath(rec['path'])
        need(not rel.is_absolute() and '..' not in rel.parts and chr(92) not in rec['path'], str(rel))
        p=root/rel
        need(p.resolve().is_relative_to(root) and p.is_file() and not p.is_symlink(),str(rel))
        need(p.stat().st_size==rec['bytes'],'size '+str(rel))
        with p.open('rb') as fi:
            need(hashlib.file_digest(fi,'sha256').hexdigest()==rec['sha256'],'SHA256 '+str(rel))
    print('PASS manifest',len(rows),'payload files, size and SHA256')
    names={r['path'] for r in rows}
    seq=['04_render/wide/H07_%04d.png'%f for f in range(1,97)]
    need(set(seq)=={n for n in names if n.startswith('04_render/')}, 'frame sequence')
    need(len({r['sha256'] for r in rows if r['path'] in seq})==96,'duplicate frames')
    for n in seq:
        verify_png(root/n,True)
    print('PASS PNG 0001-0096, 1280x720 RGB16, unique, CRC')
    for n in ['contact.png','sequence.png','compare.png','verification/repeat_0033.png']:
        verify_png(root/'08_preview'/n,'repeat' in n)
    print('PASS preview sheets and repeat frame')
    if opts.video:
        need(shutil.which('ffprobe'),'Install FFprobe to use --video')
        verify_video('07_output/H07.mp4',1280,720)
        verify_video('08_preview/H07_proxy.mp4',768,432)
    print('OK H07')
if __name__=='__main__':
    main()
