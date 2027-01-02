"""Build the HL-12 browser engine from the frozen native sources with em++."""
from pathlib import Path
import gzip
import hashlib
import json
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
wide = '--wide' in sys.argv
name = 'hl13' if wide else 'hl12'
source = root / ('training/hl-13' if wide else 'training/hl-12')
out = root / 'dist'
work = root / 'work' / (name + '-web')
work.mkdir(exist_ok=True, parents=True)
freeze = json.loads((source / 'formal/freeze.json').read_text())
for filename, digest in freeze['sources'].items():
    if hashlib.sha256((source / filename).read_bytes()).hexdigest() != digest:
        raise ValueError(f'Changed HL-12 input: {filename}')
args = json.loads((source / 'selection.json').read_text())['args']
if args != freeze['newArgs'] or len(args) != 92:
    raise ValueError('Unexpected HL-12 configuration')

if wide:
    profile = json.loads((root / 'training/hl-1ms/freeze.json').read_text())['profiles']['wide']
    assert profile['program'] == freeze['new'] and profile['forecast'] == freeze['forecast']
    args = profile['args']
    assert len(args) == 92
    for table in source.glob('*.dat'):
        assert table.read_bytes() == (root / 'training/hl-12' / table.name).read_bytes()

# Attach read-only taps to the final comparisons. Never change the frozen sources.
# Store only scores from the same pass. A skipped direction is not an illegal one.
focus = (source / 'focus.h').read_text()
def insert(anchor, code, *, after=False):
    global focus
    if focus.count(anchor) != 1:
        raise ValueError('Missing or ambiguous instrumentation site: ' + anchor)
    focus = focus.replace(anchor, anchor + '\n' + code if after else code + '\n' + anchor)

insert('int focus(const State &s){', (Path(__file__).parent / 'trace.h').read_text())
insert('    if(!c.n)return -1;', '    trace.start(c);')
insert('            float best=-1e9f;int select=0;', '            trace.clear(1);')
insert('                if(a>best){best=a;select=j;}', '                trace.put(c,j,a);')
insert('    if(depth<=2||count<=1)', '    trace.take(c,2,z);')
insert('    if(specialNext&&!added&&!(expanded||middle)' if wide else '    if(specialNext&&!(expanded||middle)', '    trace.take(c,shallow?3:4,v);')
insert('        if(rate6>0&&(h>=13||earlier>0)', '        trace.take(c,5,w);')
for d in (6, 7, 8):
    insert(f't=propagate<{d}>(c.m[other],s);', f'trace.clear({d});', after=True)
insert('                if(t>a)leader=other;', '                trace.put(c,leader,a);trace.put(c,other,t);')
insert('            float top=-1e8;', '            trace.clear(5);')
insert('                if(a>top)top=a,leader=i;', '                trace.put(c,i,a);')
(work / 'focus.h').write_text(focus)

# Reuse decide() and exactly the native option parsing, stopping before the
# simulator, random deal, warm-up game, clocks and benchmark driver.
main = (source / 'main.cpp').read_text()
init = main.split('int main(int argc,char**argv){')[1].split('    if(getenv("ARRIVALS"))')[0]
if wide:
    setup = ''.join(f'    choices[{int(k[-1])}].read({json.dumps(v)});\n'
                    for k,v in profile['forecast'].items())
    assert init.count('    loadForecast();') == 1
    init = init.replace('    loadForecast();', setup)
argv = ','.join(json.dumps(x) for x in [name, '0', '0', *args])
cpp = main.split('clock_t endTicks=')[0] + '''
extern "C" int hl_init(){
    const char* flags[] = {''' + argv + '''};
    char** argv=const_cast<char**>(flags);
    int argc=sizeof(flags)/sizeof(flags[0]);
''' + init + '''
    return 0;
}
extern "C" int hl_move(U lo,U hi,int preview,int width,int a,int b,int c,
                       int pos,int seen,int excluded,int reset){
    if(reset)current=nullptr;
    State state{Board(B(lo)|(B(hi)<<32)),{preview,width},{a,b,c},pos,seen,excluded};
    return decide(state);
}
'''
(work / (name + '.cpp')).write_text(cpp)
defines = []
for script in ['release.sh', 'pgo.sh']:
    defines += re.findall(r'-D[\w=]+', (source / script).read_text())
subprocess.run(['em++', str(work / (name + '.cpp')), '-I', str(source), *defines,
                '-std=c++20', '-O3', '-ffp-contract=off', '-fno-math-errno',
                '-fno-rtti', '-fno-exceptions', '--no-entry', '-sMODULARIZE=1',
                '-sEXPORT_ES6=1', '-sENVIRONMENT=web,worker,node', '-sFILESYSTEM=1',
                '-sALLOW_MEMORY_GROWTH=1', '-sINITIAL_MEMORY=134217728',
                '-sEXPORTED_RUNTIME_METHODS=FS',
                '-sEXPORTED_FUNCTIONS=_hl_init,_hl_move,_hl_depth,_hl_value,_hl_legal',
                '-o', str(out / (name + '-engine.js'))], check=True)

(out / (name + '-engine.wasm')).chmod(0o644)

if wide:
    sys.exit(0)  # Use the existing byte-identical HL-12 bundle.

# Several stage files are identical slices of the base table. Store each once.
payload = bytearray()
tables = {}
for path in sorted(source.glob('*.dat')):
    data = path.read_bytes()
    offset = payload.find(data)
    if offset < 0:
        offset = len(payload)
        payload.extend(data)
    tables[path.name] = [offset, len(data)]
packed = gzip.compress(payload, compresslevel=9, mtime=0)
(out / 'models/hl12.bin.gz').write_bytes(packed)
manifest = dict(bytes=len(payload), compressed=len(packed),
                sha256=hashlib.sha256(payload).hexdigest(), tables=tables)
(out / 'hl12-weights.js').write_text('// Generated by scripts/hl12/build.py\nexport default ' +
                                     json.dumps(manifest, indent=2) + ';\n')
print(f'{len(tables)} model files, {len(payload)} unique bytes, {len(packed)} compressed')
