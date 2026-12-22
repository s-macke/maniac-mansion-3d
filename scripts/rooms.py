#!/usr/bin/env python3
"""Room catalog, house validation, and independent Blender build commands."""
import argparse, json, math, re, subprocess
from pathlib import Path
from optimize_baked_glb import optimize
from room_config import load_config
ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads((ROOT / path).read_text())

def world(instance, port):
    x, y, z = port['position']; c, s = math.cos(instance['yaw']), math.sin(instance['yaw'])
    ox, oy, oz = instance['position']; nx, ny = port['outward'][:2]; nz = port['outward'][2] if len(port['outward'])==3 else 0
    return (ox+c*x-s*y, oy+s*x+c*y, oz+z), (c*nx-s*ny, s*nx+c*ny, nz)

def validate_port(port):
    hatch = port.get('kind') == 'hatch'
    normal = port['outward']
    if (len(port['position']) != 3 or len(normal) != (3 if hatch else 2)
            or not all(math.isfinite(v) for v in [*port['position'], *normal])
            or abs(math.hypot(*normal) - 1) > 1e-6
            or (hatch and normal[:2] != [0, 0])):
        raise ValueError('Invalid port placement: ' + port['id'])
    for key in ('width', 'depth' if hatch else 'height'):
        size = port.get(key, 0)
        if not math.isfinite(size) or size <= 0:
            raise ValueError(f"Invalid port {key}: {port['id']}")

def validate_aperture(a, b):
    pair = f"{a['id']} / {b['id']}"
    if a.get('kind') != b.get('kind'):
        raise ValueError('Connection kinds differ: ' + pair)
    hatch = a.get('kind') == 'hatch'
    if hatch and a['outward'][2] == b['outward'][2]:
        raise ValueError('Hatches must face each other: ' + pair)
    for dimension, tolerance in [('width', .02), ('depth', .001) if hatch else ('height', .02)]:
        if abs(a[dimension] - b[dimension]) > tolerance + 1e-9:
            raise ValueError(f'Connection {dimension}s differ: {pair}')

def validate_walk_obstacles(geometry):
    if 'stair' in geometry:
        edges = geometry.get('stairEdges', [])
        if (len(edges) != geometry['stair']['segments'] + 1
                or not all(math.isfinite(edge[side][axis]) for edge in edges
                           for side in ('left', 'right') for axis in ('x', 'y'))):
            raise ValueError('Rebuild the hall for updated stair edges')
    obstacles = {}
    for box in geometry.get('walkObstacles', []):
        name = box['id']
        if name in obstacles:
            raise ValueError('Duplicate walking obstacle: ' + name)
        low, high, position = box['min'], box['max'], box.get('position', [0, 0, 0])
        if (not len(low) == len(high) == len(position) == 3
                or not all(math.isfinite(v) for v in [*low, *high, *position, box.get('yaw', 0)])
                or any(a >= b for a, b in zip(low, high))):
            raise ValueError('Invalid walking obstacle: ' + name)
        obstacles[name] = box
    for ladder in geometry.get('ladders', []):
        box = obstacles.get(ladder['id'])
        if (not box or box.get('position') != ladder['position'] or box.get('yaw') != ladder['yaw']
                or not math.isclose(box['max'][2] - box['min'][2], ladder['height'], abs_tol=1e-6)):
            raise ValueError('Rebuild room for updated ladder bounds: ' + ladder['id'])

def catalog(require_outputs=True):
    layout = read('house/layout.json'); definitions = {}; by_instance = {}
    ids = [r['id'] for r in layout['rooms']]
    if len(set(ids)) != len(ids): raise ValueError('Duplicate house instance id')
    if layout['start'] not in ids: raise ValueError('Unknown start instance')
    groups = layout.get('spaces', [])
    grouped = [r for g in groups for r in g['rooms']]
    if len(grouped) != len(set(grouped)) or any(r not in ids for r in grouped): raise ValueError('Invalid space membership')
    if len({g['id'] for g in groups}) != len(groups) or any(g['id'] in ids or g['origin'] not in g['rooms'] for g in groups): raise ValueError('Invalid space id or origin')
    if layout.get('portalDepth', 3) != 3: raise ValueError('Portal depth must be three')
    space_of = lambda room: next((g['id'] for g in groups if room in g['rooms']), room)
    for instance in layout['rooms']:
        if len(instance['position']) != 3 or not all(math.isfinite(v) for v in [*instance['position'],instance['yaw']]):
            raise ValueError('Invalid placement: '+instance['id'])
        d = load_config(ROOT / instance['definition'], generated=require_outputs)
        if d['id'] in definitions and d != definitions[d['id']]: raise ValueError('Conflicting room definitions')
        definitions[d['id']] = d
        by_instance[instance['id']] = d
        for field in (['asset','source','baked','build'] if require_outputs else ['build']):
            if not (ROOT / d[field]).is_file(): raise ValueError('Missing '+d[field])
        if not re.fullmatch(r'[a-z][a-z0-9_]*',d['id']) or not re.fullmatch(r'[a-z][a-z0-9_]*',d['navigation']): raise ValueError('Invalid room or navigation id')
        if not (ROOT/'web/lib/rooms'/f"{d['navigation']}.ts").is_file(): raise ValueError('Missing navigation module')
        if require_outputs and d.get('sharedAssetLibrary') and not (ROOT/d['sharedAssetLibrary']).is_file(): raise ValueError('Missing shared library: '+d['sharedAssetLibrary'])
        for library in d.get('sharedAssetLibraries',{}).values():
            if require_outputs and not (ROOT/library).is_file(): raise ValueError('Missing shared library: '+library)
        if require_outputs:
            validate_walk_obstacles(d['geometry'])
        shared=d.get('geometry',{}).get('sharedAssets',[])
        shared_ids=[s['id'] for s in shared]
        if len(shared_ids)!=len(set(shared_ids)): raise ValueError('Duplicate shared instance: '+d['id'])
        if any(not s.get('library') for s in shared) and not d.get('sharedAssetLibrary'): raise ValueError('Missing shared library reference')
        nodes={l['node'] for door in d.get('geometry',{}).get('doors',[]) for l in door['leaves']}
        for s in shared:
            allowed=['Ladder_section'] if s.get('library')=='ladders' else ['Standard_leaf','Standard_plain_leaf','Standard_frame','Pool_leaf','Pool_frame','Security_leaf','Security_frame','Entrance_transom','Concealed_leaf','Grating_leaf','Dungeon_leaf','Dungeon_reinforced_leaf','Lab_leaf','Metal_leaf']
            if s.get('library') and s['library'] not in d.get('sharedAssetLibraries',{}): raise ValueError('Unknown shared library: '+s['library'])
            if s['asset'] not in allowed or len(s['matrix'])!=16 or not all(math.isfinite(v) for v in s['matrix']): raise ValueError('Invalid shared instance: '+s['id'])
            if s.get('doorNode') and s['doorNode'] not in nodes: raise ValueError('Unknown shared door hinge: '+s['id'])
        ports = [p['id'] for p in d['ports']]
        if len(ports) != len(set(ports)): raise ValueError('Duplicate port: '+d['id'])
        for p in d['ports']: validate_port(p)
    instances = {i['id']: i for i in layout['rooms']}; occupied = set()
    for link in layout['connections']:
        endpoints = []
        for end in [link['a'],link['b']]:
            key=(end['instance'],end['port'])
            if key in occupied: raise ValueError('Port connected twice: '+str(key))
            occupied.add(key); i=instances[end['instance']]
            if i.get('previewOnly'): raise ValueError('A preview-only room cannot have house connections')
            d=by_instance[i['id']]
            p=next(p for p in d['ports'] if p['id']==end['port'])
            if p['state']!='open': raise ValueError('Connection uses a closed port: '+str(key))
            if p.get('kind')!='hatch' and p.get('height', 0) < (.6 if p.get('kind')=='crawl' else 1.62): raise ValueError('Connected aperture too low: '+p['id'])
            endpoints.append((world(i,p),p))
        (a,an),(b,bn) = [v[0] for v in endpoints]
        if space_of(link['a']['instance']) == space_of(link['b']['instance']) and (math.dist(a,b)>.02 or math.dist(an,[-v for v in bn])>.01): raise ValueError('Misaligned continuous connection: '+str(link))
        validate_aperture(endpoints[0][1], endpoints[1][1])
        for (_, port), other in zip(endpoints, [link['b'], link['a']]):
            if 'destination' in port and port['destination'] != other['instance']:
                raise ValueError('Port destination differs from layout: ' + str(link))
    ladders=layout.get('ladders',[])
    if len({l['id'] for l in ladders}) != len(ladders): raise ValueError('Duplicate ladder connection')
    for ladder in ladders:
        if ladder['lower']['room']==ladder['upper']['room']: raise ValueError('Ladder endpoints must be different rooms')
        pair={(ladder[key]['room'],ladder[key]['port']) for key in ['lower','upper']}
        if not any({(link[key]['instance'],link[key]['port']) for key in ['a','b']}==pair for link in layout['connections']): raise ValueError('Ladder endpoints must share one portal connection')
        for key in ['lower','upper']:
            end=ladder[key]
            if end['room'] not in ids: raise ValueError('Unknown ladder room')
            if (end['room'],end['port']) not in occupied: raise ValueError('Ladder needs a connected hatch')
            d=by_instance[end['room']]
            port=next(p for p in d['ports'] if p['id']==end['port'])
            if port.get('kind')!='hatch' or port['outward'][2]!=(1 if key=='lower' else -1): raise ValueError('Invalid ladder hatch orientation')
            if key=='lower' and port['position'][2]<=end['landing']['height']: raise ValueError('Ladder must rise to its hatch')
            if not all(math.isfinite(v) for v in [*end['landing'].values(),*end['shaft'].values(),end['yaw']]): raise ValueError('Invalid ladder endpoint')
    crawls=layout.get('crawls',[])
    for crawl in crawls:
        pair={(crawl[key]['room'],crawl[key]['port']) for key in ['a','b']}
        if not any({(link[key]['instance'],link[key]['port']) for key in ['a','b']}==pair for link in layout['connections']): raise ValueError('Crawl requires connected endpoints')
        for key in ['a','b']:
            end=crawl[key];d=by_instance[end['room']];p=next(p for p in d['ports'] if p['id']==end['port'])
            if p.get('kind')!='crawl': raise ValueError('Crawl requires low portal ports')
        if not crawl['waypoints'] or not all(math.isfinite(v) for p in [crawl['a']['landing'],crawl['b']['landing'],*crawl['waypoints']] for v in p.values()): raise ValueError('Invalid crawl path')
    return layout, definitions

def write_changed(path, data):
    if path.is_file() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)

def compact_model(source):
    compact = source.with_name(source.stem + '_compact.glb')
    optimize(source, compact)
    return compact

def sync_model(source, folder):
    compact = compact_model(source)
    target = ROOT / 'web/public/models' / folder / source.name
    write_changed(target, compact.read_bytes())
    write_changed(target.with_suffix('.glb.gz'), compact.with_suffix('.glb.gz').read_bytes())

def sync(layout, definitions):
    # Generated browser manifest deliberately includes no Blender filesystem paths.
    rooms=[]
    for i in layout['rooms']:
        d=definitions[read(i['definition'])['id']]
        rooms.append({**{k:v for k,v in i.items() if k!='definition'},'definition':d['id']})
    for d in definitions.values():
        sync_model(ROOT / d['asset'], d['id'])
    libraries={d['sharedAssetLibrary'] for d in definitions.values() if d.get('sharedAssetLibrary')}
    libraries.update(path for d in definitions.values() for path in d.get('sharedAssetLibraries',{}).values())
    for path in sorted(libraries):
        sync_model(ROOT / path, 'shared')
    # Copy only catalogued artwork; source/ remains the authoritative input.
    originals=ROOT/'web/public/originals';originals.mkdir(parents=True,exist_ok=True)
    for background in sorted({b for d in definitions.values() for b in d['backgrounds']}):
        if not re.fullmatch(r'[0-9]{3}',background): raise ValueError('Invalid background: '+background)
        write_changed(originals/f'{background}.png', (ROOT/'source'/f'room {background}.png').read_bytes())
    runtime={**layout,'rooms':rooms,'definitions':{k:{**{field:d[field] for field in ['id','label','backgrounds','navigation','bounds','spawn','geometry','ports']},'asset':'/models/'+d['id']+'/'+Path(d['asset']).name,**({'sharedAssetLibrary':'/models/shared/'+Path(d['sharedAssetLibrary']).name} if d.get('sharedAssetLibrary') else {}),**({'sharedAssetLibraries':{id:'/models/shared/'+Path(path).name for id,path in d['sharedAssetLibraries'].items()}} if d.get('sharedAssetLibraries') else {})} for k,d in definitions.items()}}
    write_changed(ROOT/'web/lib/house/generated.json', (json.dumps(runtime,indent=2)+'\n').encode())
    names=sorted({d['navigation'] for d in definitions.values()})
    imports=[f"import * as room_{i} from '../rooms/{name}';" for i,name in enumerate(names)]
    registry="// Generated by scripts/build.py sync; edit room packages instead.\nimport type { Navigation } from './types';\n"+'\n'.join(imports)+"\nexport const adapters:Record<string,Navigation>={"+','.join(f'{name}:room_{i}' for i,name in enumerate(names))+"};\n"
    write_changed(ROOT/'web/lib/house/adapters.generated.ts', registry.encode())
    print('Synced',len(rooms),'house unit(s); losslessly optimized exports and gzip downloads prepared.')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['list','check','sync','build','bake'])
    parser.add_argument('room',nargs='?');parser.add_argument('--blender',default=str(ROOT/'blender-4.2.3-linux-x64/blender'))
    args=parser.parse_args();layout,definitions=catalog(require_outputs=args.command in ['check','sync'])
    if args.command=='list':
        for id,d in definitions.items():print(id+' — '+d['label']+' — backgrounds '+', '.join(d['backgrounds']))
    elif args.command=='check':print('House definitions, assets, navigation modules, and connections valid.')
    elif args.command=='sync':sync(layout,definitions)
    else:
        if args.room not in definitions:parser.error('Choose a room from the list command')
        d=definitions[args.room]
        script=d['build'] if args.command=='build' else 'scripts/blender_shared/bake.py'
        subprocess.run([args.blender,'-b','-t','8','--python-exit-code','1','--python',str(ROOT/script),'--','--room-config',str(ROOT/next(i['definition'] for i in layout['rooms'] if read(i['definition'])['id']==args.room))],check=True,cwd=ROOT)

if __name__=='__main__': main()
