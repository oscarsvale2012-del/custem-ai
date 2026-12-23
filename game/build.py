"""python build.py api.json     ->  Bodycam_and_F16.rbxlx: one Roblox place with everything in it. The bodycam range with the AR-15 and the Deagle, and next to it the F-16 on its airfield.
It takes the scripts and the plans of the two projects (../ar15-fps and ../f16); the 3D models are uploaded by publish.py and loaded when the game starts."""
import os, sys, re, json, importlib.util
H = os.path.dirname(os.path.abspath(__file__))
def load(name, path): sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
J = load('jet_place', H + '/../f16/scripts/place.py'); P = J.P; O, part, bo, fl, tok, col = P.O, P.part, P.bo, P.fl, P.tok, P.col; GUNS = H + '/../ar15-fps/roblox'
JET = (100., 60.)                                                         # where the pilot sits (x, z). The jet looks to +z, away from the range
HALF = [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]                                # half a turn


def moved(s):
    """turns the airfield around and puts it next to the range (only places in the world, not the joints of the rig)"""
    def f(m):
        v = [float(x) for x in re.findall(r'>(-?[\d.e+-]+)<', m.group(0))]; p = [JET[0] - v[0], v[1], JET[1] - v[2]]; return P.cframe(p, P.mul(HALF, [v[3:6], v[6:9], v[9:12]]))
    return re.sub(r'<CoordinateFrame name="CFrame">.*?</CoordinateFrame>', f, s)


def airfield():
    """concrete apron, chocks, and the long field with the empty steel boxes"""
    s = J.chocks(); assert s.count('<Item') == 4
    s += part('Apron', (0, -.6, 14), (150, 1.2, 150), 'Concrete', (158, 157, 150)) + ''.join(part('Joint', (x, .01, 14), (.18, .03, 150), 'Concrete', (120, 119, 114), solid=False) + part('Joint', (0, .012, 14 + x), (150, .03, .18), 'Concrete', (120, 119, 114), solid=False) for x in (-50, -25, 0, 25, 50))
    s += part('Line', (0, .03, 4), (.8, .05, 120), 'SmoothPlastic', (226, 178, 42), solid=False) + part('Stop', (0, .035, -34), (14, .05, .8), 'SmoothPlastic', (226, 178, 42), solid=False)
    s += part('Field', (0, -1.3, -110 - 550), (1300, 2, 1100), 'Grass', (104, 112, 72))
    return O.item('Folder', 'Airfield', '', s + J.targets())


def nobody(jet):
    """nobody sits in the jet: you walk up to it and get in yourself, without a pilot's suit and without a body in front of the cockpit"""
    for k, v in (('StartInside', 'false'), ('FlightSuit', 'false'), ('ShowBody', 'false')): jet, n = re.subn(rf'(\t{k} = )true', rf'\g<1>{v}', jet); assert n == 1, k
    a = jet.index('<Item class="Model"', jet.index('>R6 Pilot<') - 200); depth = 0
    for m in re.finditer(r'<Item |</Item>', jet[a:]):
        depth += 1 if m.group(0) == '<Item ' else -1
        if not depth: cut = jet[a:a + m.end()]; break
    assert cut.count('Motor6D') and 'PilotSeat' not in cut and 'StandIn' not in cut and '>R6 Pilot<' in cut[:200]; return jet.replace(cut, '')


def main():
    api = json.load(open(sys.argv[1])); P.E.update(api['enums']); O.n = 0
    old = P.kit('Wall_A', (-6.5, 0, -5.5), -90); n = O.n; O.n = 0; walk = P.corridor(); body = re.sub(r' referent="R\d+"', '', old); parts = [m for m in re.finditer(r'<Item class="Model" referent="R\d+"><Properties><string name="Name">Wall_A</string>.*?</Item>\n</Item>\n', walk, re.S)]
    behind = [m for m in parts if re.sub(r' referent="R\d+"', '', m.group(0)) == body]; assert len(behind) == 1, len(behind)
    walk = walk[:behind[0].start()] + P.kit('EndWall', (0, 0, .95)) + walk[behind[0].end():]                              # the wall behind the start gets a wide opening, so that you can walk in and out
    yard = P.yard(); path = part('Way', (24, -.36, 62), (18, .3, 124), 'Pebble', (128, 122, 110)) + part('Way', (0, -.35, 8), (32, .3, 14), 'Pebble', (128, 122, 110))
    start = part('Start', (20, .5, 105), (6, 1, 6), turn=-21, clear=1, solid=False, query=False, cls='SpawnLocation', shadow=False, extra='<int name="Duration">0</int>' + bo('Neutral', True))
    code = lambda f: '<ProtectedString name="Source">' + P.escape(open(f'{H}/{f}').read()) + '</ProtectedString>'; jet = nobody(J.cockpit())
    b = O.item('Workspace', 'Workspace', bo('StreamingEnabled', False) + fl('Gravity', 196.2) + fl('FallenPartsDestroyHeight', -200), O.item('Folder', 'Bodycam_Range', '', walk + yard + path + start) + moved(airfield()) + moved(jet))
    b += O.item('Lighting', 'Lighting', col('Ambient', (30, 34, 39)) + col('OutdoorAmbient', (106, 118, 132)) + fl('Brightness', 3.8) + fl('EnvironmentDiffuseScale', 1) + fl('EnvironmentSpecularScale', 1) + fl('ExposureCompensation', -.35) + bo('GlobalShadows', True) + fl('ShadowSoftness', .16)
                + tok('LightingStyle', 'LightingStyle', 'Realistic') + bo('PrioritizeLightingQuality', True) + '<token name="Technology">4</token><string name="TimeOfDay">08:40:00</string>' + fl('GeographicLatitude', 40), O.item('Sky', 'Sky'))
    b += O.item('ReplicatedStorage', 'ReplicatedStorage', '', P.scripts(GUNS + '/src'))
    b += O.item('StarterPlayer', 'StarterPlayer', tok('CameraMode', 'CameraMode', 'LockFirstPerson') + fl('CharacterWalkSpeed', 15), O.item('StarterPlayerScripts', 'StarterPlayerScripts') + O.item('StarterCharacterScripts', 'StarterCharacterScripts'))
    b += O.item('ServerScriptService', 'ServerScriptService', '', O.item('Script', 'R6', bo('Disabled', False) + tok('RunContext', 'RunContext', 'Server') + code('R6.lua'))) + O.item('SoundService', 'SoundService', P.SILENT_ROOMS) + ''.join(O.item(k, k) for k in ('ServerStorage', 'StarterGui')) + O.item('Players', 'Players', bo('CharacterAutoLoads', True))
    r = re.findall(r'referent="(R\d+)"', b); assert len(r) == len(set(r)), 'a number is used twice'
    f = H + '/Bodycam_and_F16.rbxlx'; open(f, 'w').write('<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" version="4">\n' + b + '</roblox>\n'); print('place', O.n, 'things', os.path.getsize(f) // 1024, 'KB')


if __name__ == '__main__': main()
