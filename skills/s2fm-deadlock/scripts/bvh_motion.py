"""Read bounded BVH data in the declared Euler channel order."""

import hashlib
import math
from pathlib import Path
import re

MAX_BYTES=32*1024*1024
MAX_FRAMES=100000
MAX_JOINTS=512


def _qmul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return [w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z]


def _rotation(axis,degrees):
    angle=math.radians(degrees)/2;s=math.sin(angle);c=math.cos(angle)
    return {'X':[s,0,0,c],'Y':[0,s,0,c],'Z':[0,0,s,c]}[axis]


def read_bvh(path):
    path=Path(path)
    if not path.is_file() or path.stat().st_size>MAX_BYTES:raise ValueError('Missing or oversized BVH')
    content=path.read_bytes();text=content.decode('utf-8-sig')
    split=re.split(r'\bMOTION\b',text,maxsplit=1)
    if len(split)!=2:raise ValueError('BVH MOTION section missing')
    tokens=re.findall(r'\{|\}|[^\s{}]+',split[0]);i=0;bones=[];seen=set()
    def take(expected=None):
        nonlocal i
        if i>=len(tokens):raise ValueError('Truncated BVH hierarchy')
        value=tokens[i];i+=1
        if expected is not None and value.upper()!=expected.upper():raise ValueError('Expected %s, got %s' %(expected,value))
        return value
    def number():
        value=float(take())
        if not math.isfinite(value):raise ValueError('Nonfinite BVH value')
        return value
    def joint(parent,kind):
        name=take()
        if name in seen or len(bones)>=MAX_JOINTS:raise ValueError('Duplicate or excessive joints')
        seen.add(name);bone={'name':name,'parent':parent,'position':None,'channels':None};bones.append(bone)
        take('{')
        while True:
            term=take()
            if term=='}':break
            if term=='OFFSET':bone['position']=[number(),number(),number()]
            elif term=='CHANNELS':
                count=int(take())
                if not 0<=count<=6:raise ValueError('Invalid BVH channel count')
                channels=[take() for _ in range(count)]
                if len(set(channels))!=len(channels) or any(not re.fullmatch(r'[XYZ](position|rotation)',ch) for ch in channels):raise ValueError('Unknown or duplicate BVH channel')
                rotation_seen=False
                for ch in channels:
                    if ch.endswith('rotation'):rotation_seen=True
                    elif rotation_seen:raise ValueError('Interleaved translation/rotation channels unsupported')
                bone['channels']=channels
            elif term=='JOINT':joint(name,'JOINT')
            elif term=='End':
                take('Site');take('{');take('OFFSET');number();number();number();take('}')
            else:raise ValueError('Unexpected BVH hierarchy term '+term)
        if bone['position'] is None or bone['channels'] is None:raise ValueError('Joint missing offset or channels')
    take('HIERARCHY');take('ROOT');joint(None,'ROOT')
    if i!=len(tokens):raise ValueError('Unexpected trailing hierarchy content')
    lines=split[1].splitlines()
    lines=[line.strip() for line in lines if line.strip()]
    if len(lines)<3:raise ValueError('Incomplete motion')
    match=re.fullmatch(r'Frames:\s*(\d+)',lines[0],re.I);timing=re.fullmatch(r'Frame\s+Time:\s*([\d.eE+-]+)',lines[1],re.I)
    if not match or not timing:raise ValueError('Invalid BVH motion header')
    count=int(match[1]);frame_time=float(timing[1]);width=sum(len(x['channels']) for x in bones)
    if not 2<=count<=MAX_FRAMES or not 0<frame_time<=1 or len(lines)-2!=count:raise ValueError('Invalid frame count or time')
    def parse_line(line):
        values=[float(x) for x in line.split()]
        if len(values)!=width or any(not math.isfinite(x) for x in values):raise ValueError('Invalid BVH frame')
        positions=[];rotations=[];at=0
        for bone in bones:
            p=bone['position'][:];q=[0.,0.,0.,1.]
            for channel in bone['channels']:
                value=values[at];at+=1;axis=channel[0]
                if channel.endswith('position'):p['XYZ'.index(axis)]+=value
                else:q=_qmul(q,_rotation(axis,value))
            positions.append(p);rotations.append(q)
        return positions,rotations
    return {'path':path,'sha256':hashlib.sha256(content).hexdigest(),'bones':bones,'frames':lines[2:],
            'frame_count':count,'frame_time':frame_time,'parse_frame':parse_line}
