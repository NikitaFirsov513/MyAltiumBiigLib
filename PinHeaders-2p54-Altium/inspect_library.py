from pathlib import Path
import ast,struct,re,json
root=Path(__file__).resolve().parents[3]
node=next(x for x in ast.parse((root/'tmp/review_noisecam_pcb.py').read_text(encoding='utf-8')).body if isinstance(x,ast.ClassDef) and x.name=='Compound')
U32=lambda b,o:struct.unpack_from('<I',b,o)[0]
U16=lambda b,o:struct.unpack_from('<H',b,o)[0]
exec(compile(ast.Module(body=[node],type_ignores=[]),'cfb-reader','exec'))
base=Path(__file__).resolve().parent
for fn in ['Headers.SchLib','Headers.PcbLib']:
    c=Compound(base/fn)
    print(fn)
    print('\n'.join(c.streams.keys()))
    for name,data in c.streams.items():
        if name.endswith('/Parameters') or fn.endswith('SchLib') and name.endswith('/Data'):
            values=re.findall(rb'(?:LIBREFERENCE|LIBREF|MODELNAME|MODELTYPE|PATTERN|DESCRIPTION|LIBRARYNAME|FILENAME|LIBRARYPATH)=[^|\x00\r\n]+',data,re.I)
            if values:print(name, [v.decode('cp1252',errors='replace') for v in values])
