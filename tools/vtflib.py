"""VTF decoding helpers shared by the texture tools (decode(bytes) -> w, h, rgba; png(path, w, h, rgba))."""
import struct,sys,zlib
def png(fn,w,h,rgba):
    raw=b''.join(b'\0'+rgba[y*w*4:(y+1)*w*4] for y in range(h))
    def ch(t,d): c=t+d; return struct.pack('>I',len(d))+c+struct.pack('>I',zlib.crc32(c)&0xffffffff)
    open(fn,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b''))
def c565(c): return (((c>>11)&31)*255//31,((c>>5)&63)*255//63,(c&31)*255//31)
def dxt(data,w,h,fmt):
    out=bytearray(w*h*4); bs=8 if fmt=='dxt1' else 16; p=0
    for by in range(0,h,4):
        for bx in range(0,w,4):
            blk=data[p:p+bs]; p+=bs
            alpha=[255]*16
            if fmt=='dxt5':
                a0,a1=blk[0],blk[1]; bits=int.from_bytes(blk[2:8],'little')
                pal=[a0,a1]+([((6-i)*a0+(i+1)*a1)//7 for i in range(6)] if a0>a1 else [((4-i)*a0+(i+1)*a1)//5 for i in range(4)]+[0,255])
                alpha=[pal[(bits>>(3*i))&7] for i in range(16)]; cb=blk[8:]
            elif fmt=='dxt3':
                bits=int.from_bytes(blk[0:8],'little'); alpha=[((bits>>(4*i))&15)*17 for i in range(16)]; cb=blk[8:]
            else: cb=blk
            c0,c1,idx=struct.unpack('<HHI',cb)
            a,b=c565(c0),c565(c1)
            if c0>c1 or fmt!='dxt1': cols=[a,b,tuple((2*x+y)//3 for x,y in zip(a,b)),tuple((x+2*y)//3 for x,y in zip(a,b))]
            else: cols=[a,b,tuple((x+y)//2 for x,y in zip(a,b)),(0,0,0)]
            for i in range(16):
                x,y=bx+i%4,by+i//4
                if x<w and y<h:
                    c=cols[(idx>>(2*i))&3]; al=alpha[i]
                    if fmt=='dxt1' and c0<=c1 and ((idx>>(2*i))&3)==3: al=0
                    o=(y*w+x)*4; out[o:o+4]=bytes((*c,al))
    return bytes(out)
def decode(d):
    
    ver=struct.unpack('<II',d[4:12]); hs=struct.unpack('<I',d[12:16])[0]
    w,h=struct.unpack('<HH',d[16:20]); frames=struct.unpack('<H',d[24:26])[0]
    fmt_id=struct.unpack('<i',d[52:56])[0]; mips=d[56]; lfmt=struct.unpack('<i',d[57:61])[0]; lw,lh=d[61],d[62]
    depth=struct.unpack('<H',d[63:65])[0] if ver[1]>=2 else 1
    names={13:'dxt1',14:'dxt3',15:'dxt5',0:'rgba8888',2:'rgb888',3:'bgr888',12:'bgra8888',20:'dxt1'}
    fmt=names.get(fmt_id); print(ver,w,h,'fmt',fmt_id,fmt,'mips',mips,'frames',frames)
    def size(fmt,w,h):
        if fmt.startswith('dxt'): return max(1,(w+3)//4)*max(1,(h+3)//4)*(8 if fmt=='dxt1' else 16)
        return w*h*(4 if '8888' in fmt else 3)
    # find high-res data: it's at end of file (largest mip last)
    if ver[1]>=3:
        n=struct.unpack('<I',d[80:84])[0]; off=None
        for i in range(n):
            tag,fl,o=struct.unpack('<3sBI',d[88+8*i:96+8*i])
            if tag==b'\x30\0\0': off=o
        end=off+sum(size(fmt,max(1,w>>m),max(1,h>>m))*frames for m in range(mips))
    else: end=len(d)
    sz=size(fmt,w,h); data=d[end-sz*frames:end-sz*(frames-1)] if frames>1 else d[end-sz:end]
    if fmt.startswith('dxt'): rgba=dxt(data,w,h,fmt)
    else:
        bpp=4 if '8888' in fmt else 3; rgba=bytearray()
        for i in range(w*h):
            px=data[i*bpp:(i+1)*bpp]
            if fmt.startswith('bgr'): px=bytes((px[2],px[1],px[0]))+px[3:]
            rgba+=px+(b'\xff' if bpp==3 else b'')
        rgba=bytes(rgba)
    return w,h,rgba
