"""Look into the decrypted program (addresses are module addresses; in the emulator add 0x08804000).
  python tools/disasm.py ref HEX...  | dis HEX COUNT | calls HEX      needs: pip install capstone"""
import struct,sys,capstone as C
b=open('work/source/eboot/EBOOT.dec.bin','rb').read(); O=0xA0; END=0x1f0000
W=lambda i: struct.unpack_from('<I',b,i+O)[0]
def refs(ts):
    hi={}
    for i in range(0,END,4):
        w=W(i); op=w>>26; rs=w>>21&31; rt=w>>16&31; im=w&0xffff; s=im-65536 if im&0x8000 else im
        if op==15: hi[rt]=im<<16
        elif op in(9,32,33,35,36,37,40,41,43,49,57) and rs in hi and (hi[rs]+s)&0xffffffff in ts: yield i,(hi[rs]+s),op
def dis(a,n):
    x=C.Cs(C.CS_ARCH_MIPS,C.CS_MODE_MIPS32+C.CS_MODE_LITTLE_ENDIAN); x.skipdata=True
    for q in x.disasm(b[a+O:a+O+4*n],a): print('%x %s %s'%(q.address,q.mnemonic,q.op_str))
c=sys.argv[1]
if c=='ref':
    for r in refs({int(x,16) for x in sys.argv[2:]}): print('%x -> %x op%d'%r)
elif c=='dis': dis(int(sys.argv[2],16),int(sys.argv[3]))
else:
    t=int(sys.argv[2],16)>>2
    for i in range(0,END,4):
        w=W(i)
        if w>>26==3 and w&0x3ffffff==t: print('%x'%i,[ '%x'%W(j) for j in range(i-16,i+8,4)])
