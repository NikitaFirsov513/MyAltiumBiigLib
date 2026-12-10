from pathlib import Path
import ast,struct,zlib,re,json
base=Path(__file__).resolve().parent
root=base.parents[2]
U32=lambda b,o:struct.unpack_from('<I',b,o)[0]
U16=lambda b,o:struct.unpack_from('<H',b,o)[0]
I32=lambda b,o:struct.unpack_from('<i',b,o)[0]
node=next(x for x in ast.parse((root/'tmp/review_noisecam_pcb.py').read_text(encoding='utf-8')).body if isinstance(x,ast.ClassDef) and x.name=='Compound')
exec(compile(ast.Module(body=[node],type_ignores=[]),'cfb-reader','exec'))
packed=Compound(base/'Miscellaneous Connectors.IntLib')
dest=base/'verified-content';dest.mkdir(exist_ok=True)
for key,name in [('SchLib/0.schlib','StandardConnectors.SchLib'),('PCBLib/0.pcblib','StandardConnectors.PcbLib')]:
    assert packed.streams[key][0]==2
    (dest/name).write_bytes(zlib.decompress(packed.streams[key][1:]))
sch=Compound(dest/'StandardConnectors.SchLib');pcb=Compound(dest/'StandardConnectors.PcbLib')
checks=[]
for symbol,footprint in [('Header 3','HDR1X3'),('Header 5','HDR1X5'),('Header 5X2','HDR2X5')]:
    data=sch.streams[symbol+'/Data']
    models=[x.decode() for x in re.findall(rb'MODELNAME=([^|\x00]+)',data,re.I)]
    assert footprint in models,(symbol,models)
    raw=pcb.streams[footprint+'/Data'];pos=4+U32(raw,0);pads=[]
    while pos<len(raw):
        typ=raw[pos];pos+=1;subs=[]
        assert typ in [1,2,3,4,5,6,11,12],(footprint,typ,pos)
        count=6 if typ==2 else 2 if typ==5 else 1
        for _ in range(count):
            n=U32(raw,pos);pos+=4;subs.append(raw[pos:pos+n]);pos+=n
        if typ==2:
            d=subs[4];pads.append(dict(pin=subs[0][1:1+subs[0][0]].decode(),
                x_mm=I32(d,13)*.00000254,y_mm=I32(d,17)*.00000254,
                hole_mm=I32(d,45)*.00000254,pad_x_mm=I32(d,21)*.00000254,pad_y_mm=I32(d,25)*.00000254))
    assert len(pads)=={'Header 3':3,'Header 5':5,'Header 5X2':10}[symbol]
    nearest=min(((a['x_mm']-b['x_mm'])**2+(a['y_mm']-b['y_mm'])**2)**.5 for i,a in enumerate(pads) for b in pads[:i])
    assert abs(nearest-2.54)<.0001,(footprint,nearest)
    checks.append(dict(symbol=symbol,footprint=footprint,nearest_pitch_mm=nearest,pads=pads))
(base/'verification.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
for row in checks:print(row['symbol'],row['footprint'],'pitch',row['nearest_pitch_mm'],'holes',sorted({round(p['hole_mm'],4) for p in row['pads']}))
