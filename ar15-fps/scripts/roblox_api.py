"""Every class, property and enum number of Roblox, read from the type files of roblox-ts.
python roblox_api.py path/to/node_modules/@rbxts/types api.json        (npm install @rbxts/types)"""
import re,json,sys
D=sys.argv[1]+'/include/generated/'
C={}
for f,sec in (('None.d.ts','none'),('PluginSecurity.d.ts','plugin')):
    cur=None
    for l in open(D+f):
        m=re.match(r'interface (\w+)(?:<.*>)? extends (\w+)',l) or re.match(r'interface (Instance|Object|RBXObject)\b()',l)
        if m: cur=C.setdefault(m[1],dict(base=m[2] or None,p={},m=[],e=[])); continue
        if l.startswith('}'): cur=None
        if cur is None: continue
        m=re.match(r'\s+(readonly )?(get |set )?([A-Z]\w*)(\([^)]*\))?\??: (.*);',l) or re.match(r'\s+(readonly )?(get |set )?([A-Z]\w*)(\([^)]*\)?.*)?: (.*);',l)
        if not m: 
            m=re.match(r'\s+([A-Z]\w*)[<(]',l)
            if m: cur['m'].append(m[1])
            continue
        ro,gs,n,args,t=m.groups()
        if 'RBXScriptSignal' in t: cur['e'].append(n); continue
        if args and not gs or l.strip().startswith(n+'('): cur['m'].append(n); continue
        if n in cur['p'] and sec=='plugin':
            if gs=='set ': cur['p'][n]['w']='plugin'
            continue
        if n in cur['p'] and gs=='set ': cur['p'][n]['w']=sec; continue
        cur['p'][n]=dict(t=t.replace(' | undefined',''),sec=sec,w=None if ro or gs=='get ' else sec)
E={}; en=None; it=None
for l in open(D+'enums.d.ts'):
    m=re.match(r'    export namespace (\w+)',l)
    if m: en=E.setdefault(m[1],{}); continue
    m=re.match(r'        export interface (\w+) extends globalThis.EnumItem',l)
    if m: it=m[1]; continue
    m=re.match(r'\s+Value: (\d+);',l)
    if m and it: en[it]=int(m[1]); it=None
for n,b in (('RemoteEvent','BaseRemoteEvent'),('BindableEvent','Instance')):
    c=C.setdefault(n,dict(base=b,p={},m=[],e=[]))
    c['m']+=['FireServer','FireClient','FireAllClients'] if n=='RemoteEvent' else ['Fire']; c['e']+=['OnServerEvent','OnClientEvent'] if n=='RemoteEvent' else ['Event']
json.dump(dict(classes=C,enums=E),open(sys.argv[2],'w'))
print(len(C),'classes',len(E),'enums')
