"""Human-readable schematic: wired topology, grouped blocks. Keeps symbol UUIDs so the PCB stays linked.
usage: build_sch2.py out.kicad_sch symuuid.json ROOT_UUID PROJECT"""
import re, uuid, math, sys, json, design
SYMDIR="/usr/share/kicad/symbols/"
OUT,UJSON,ROOT,PROJECT=sys.argv[1:5]
SYMU=json.load(open(UJSON))
def U(): return str(uuid.uuid4())
def extract(lib,name):
    txt=open(SYMDIR+lib+".kicad_sym").read(); i=txt.index(f'\n  (symbol "{name}"')+1; d=0
    for j in range(i,len(txt)):
        if txt[j]=='(': d+=1
        elif txt[j]==')':
            d-=1
            if d==0: return txt[i:j+1]
def pins_of(body):
    res={}
    for um in re.finditer(r'\(symbol "([^"]*?)_(\d+)_(\d+)"(.*?)(?=\n    \(symbol "|\Z)',body,re.S):
        unit=int(um.group(2))
        for pm in re.finditer(r'\(pin \w+ \w+ \(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]+)"',um.group(4),re.S):
            res[(pm.group(4),unit)]=(float(pm.group(1)),float(pm.group(2)))
    return res
LIB={}
def libsym(lid):
    if lid not in LIB:
        lib,name=lid.split(":"); body=extract(lib,name).replace(f'(symbol "{name}"',f'(symbol "{lid}"',1)
        LIB[lid]=(body,pins_of(body))
    return LIB[lid]
PART={p["ref"]:p for p in design.parts}
items=[]; npwr=[0]
def R2(v): return round(v,2)
def place(ref,lid,x,y,rot,unit=1,fields="v"):
    """fields: 'v' text to the right (vertical part), 'h' above/below (horizontal part)"""
    p=PART[ref]; body,pins=libsym(lid)
    uid=SYMU[ref] if unit==1 and ref in SYMU else U()
    if fields=="v": rp,vp,j=(x+2.54,y-1.27),(x+2.54,y+1.27),"left"
    elif fields=="h": rp,vp,j=(x,y-3.81),(x,y+3.81),"center"
    else: rp,vp,j=fields
    s=f'  (symbol (lib_id "{lid}") (at {R2(x)} {R2(y)} {rot}) (unit {unit}) (in_bom {"no" if ref[0]=="H" else "yes"}) (on_board yes) (dnp no) (uuid {uid})\n'
    for n,v,pos,hide in (("Reference",ref,rp,""),("Value",p["value"],vp,""),("Footprint",p["fp"],(x,y),"hide"),("Datasheet","",(x,y),"hide"),("MPN",p["mpn"],(x,y),"hide"),("Note",p["note"],(x,y),"hide")):
        fa=90 if rot in (90,270) else 0
        s+=f'    (property "{n}" "{v}" (at {R2(pos[0])} {R2(pos[1])} {fa}) (effects (font (size 1.27 1.27)){"" if j=="center" else " (justify "+j+")"} {hide}))\n'
    for (num,u) in pins:
        if u in (0,unit): s+=f'    (pin "{num}" (uuid {U()}))\n'
    s+=f'    (instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit {unit}))))\n  )\n'
    items.append(s)
    r=math.radians(rot); out={}
    for (num,u),(px,py) in pins.items():
        if u in (0,unit):
            rx=px*math.cos(r)-py*math.sin(r); ry=px*math.sin(r)+py*math.cos(r); out[num]=(R2(x+rx),R2(y-ry))
    return out
def wire(*pts):
    for a,b in zip(pts[:-1],pts[1:]):
        items.append(f'  (wire (pts (xy {R2(a[0])} {R2(a[1])}) (xy {R2(b[0])} {R2(b[1])})) (stroke (width 0) (type default)) (uuid {U()}))\n')
def junc(x,y): items.append(f'  (junction (at {R2(x)} {R2(y)}) (diameter 0) (color 0 0 0 0) (uuid {U()}))\n')
def label(name,x,y,ang=0,glob=False):
    just="left" if ang in (0,90) else "right"
    if glob:
        items.append(f'  (global_label "{name}" (shape input) (at {R2(x)} {R2(y)} {ang}) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify {just})) (uuid {U()})\n    (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {R2(x)} {R2(y)} 0) (effects (font (size 1.27 1.27)) hide)))\n')
    else:
        items.append(f'  (label "{name}" (at {R2(x)} {R2(y)} {ang}) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {U()}))\n')
def pwr(lid,x,y,rot=0):
    libsym(lid); npwr[0]+=1; ref=f"#{'PWR' if 'GND' in lid else 'FLG'}{npwr[0]:03d}"; val=lid.split(':')[1]
    dy=3.81 if rot==0 else -3.81
    items.append(f'  (symbol (lib_id "{lid}") (at {R2(x)} {R2(y)} {rot}) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U()})\n'
      f'    (property "Reference" "{ref}" (at {R2(x)} {R2(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
      f'    (property "Value" "{val}" (at {R2(x)} {R2(y+dy) if "GND" in lid else R2(y-3.81)} 0) (effects (font (size 1.27 1.27)){" hide" if "GND" in lid else ""}))\n'
      f'    (property "Footprint" "" (at {R2(x)} {R2(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
      f'    (property "Datasheet" "" (at {R2(x)} {R2(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
      f'    (pin "1" (uuid {U()}))\n    (instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1))))\n  )\n')
def gnd(x,y,rot=0): pwr("power:GND",x,y,rot)
def text(s,x,y,size=1.27,bold=False):
    items.append(f'  (text "{s}" (at {R2(x)} {R2(y)} 0) (effects (font (size {size} {size}){" bold" if bold else ""}) (justify left bottom)) (uuid {U()}))\n')

g=2.54
# ================= RF chain =================
OY=33*g; H=14*g
text("RF: 2-stage reflection-type phase shifter (LO path)",25.4,30.48,2.0,True)
text("Lumped branch-line 90deg hybrid (35.4ohm arms = L35, 50ohm arms = L50, shunt Csh) + varactor reflective loads (Ls + SMV1234)",25.4,35.56)
text("All 4 hybrid nodes of a stage are DC-connected through the inductors -> one 10k bias feed per stage. C1/C6/C11 block DC.",25.4,39.37)
j1=place("J1","Connector:Conn_Coaxial",14*g,OY,180,fields=((14*g,OY+7.62),(14*g,OY+10.16),"center"))
gnd(j1["2"][0],j1["2"][1],180)
c1=place("C1","Device:C_Small",20*g,OY,90,fields="h")
wire(j1["1"],c1["1"]); label("RFIN",j1["1"][0]+1.27,OY)
def stage(n,ox,cref,lref,dref,rref):
    A=(ox,OY);D=(ox+H,OY);B=(ox,OY+H);C=(ox+H,OY+H)
    L=[f"L{lref+i}" for i in range(6)]; Cs=[f"C{cref+i}" for i in range(4)]
    text(f"STAGE {n}  (hybrid: A=in, D=out, B/C=reflective ports)",ox-3*g,OY-8*g,1.5,True)
    p=place(L[1],"Device:L_Small",ox+H/2,OY,90,fields="h"); wire(A,p["1"]); wire(p["2"],D)
    p=place(L[2],"Device:L_Small",ox+H/2,OY+H,90,fields="h"); wire(B,p["1"]); wire(p["2"],C)
    p=place(L[0],"Device:L_Small",ox,OY+H/2,0); wire(A,p["1"]); wire(p["2"],B)
    p=place(L[3],"Device:L_Small",ox+H,OY+H/2,0); wire(D,p["1"]); wire(p["2"],C)
    p=place(Cs[0],"Device:C_Small",ox,OY-2*g,180,fields=((ox+2.54,OY-2*g-1.27),(ox+2.54,OY-2*g+1.27),"right")); wire(p["1"],A); gnd(*p["2"],180)
    p=place(Cs[3],"Device:C_Small",ox+H,OY-2*g,180,fields=((ox+H+2.54,OY-2*g-1.27),(ox+H+2.54,OY-2*g+1.27),"right")); wire(p["1"],D); gnd(*p["2"],180)
    p=place(Cs[1],"Device:C_Small",ox-2*g,OY+H,270,fields=((ox-2*g,OY+H-6.35),(ox-2*g,OY+H-3.81),"center")); wire(p["1"],B); gnd(p["2"][0],p["2"][1],270)
    p=place(Cs[2],"Device:C_Small",ox+H+2*g,OY+H,90,fields=((ox+H+2*g,OY+H-6.35),(ox+H+2*g,OY+H-3.81),"center")); wire(C,p["1"]); gnd(p["2"][0],p["2"][1],90)
    s=f"S{n}_"
    for node in (A,B,C,D): junc(*node)
    label(s+"A",ox+1.27,OY); label(s+"D",ox+H+1.27,OY); label(s+"B",ox+1.27,OY+H); label(s+"C",ox+H-1.27,OY+H,180)
    for col,lr,dr,nn in ((ox,L[4],f"D{dref}","BV"),(ox+H,L[5],f"D{dref+1}","CV")):
        top=(col,OY+H)
        p=place(lr,"Device:L_Small",col,OY+H+2*g,0); wire(top,p["1"]); bv=(col,OY+H+4*g); wire(p["2"],bv)
        d=place(dr,"Device:D_Capacitance",col,OY+H+5*g+3.81,270,fields=((col+3.81,OY+H+5*g+2.54),(col+3.81,OY+H+5*g+5.08),"left")); wire(bv,d["1"]); gnd(*d["2"])
        if nn=="BV":
            junc(*bv)
            r=place(f"R{rref}","Device:R_Small",col-4*g,OY+H+4*g,90,fields="h"); wire(r["2"],bv)
            wire(r["1"],(col-7*g,OY+H+4*g)); label(f"BIAS{n}",col-7*g,OY+H+4*g,180)
    return A,D
ox1=26*g; A1,D1=stage(1,ox1,2,1,1,1); wire(c1["2"],A1)
c6=place("C6","Device:C_Small",ox1+H+7*g,OY,90,fields="h"); wire(D1,c6["1"])
ox2=ox1+H+14*g; A2,D2=stage(2,ox2,7,7,3,2); wire(c6["2"],A2)
c11=place("C11","Device:C_Small",ox2+H+7*g,OY,90,fields="h"); wire(D2,c11["1"])
j2=place("J2","Connector:Conn_Coaxial",ox2+H+13*g,OY,0,fields=((ox2+H+13*g,OY-7.62),(ox2+H+13*g,OY-10.16),"center"))
wire(c11["2"],j2["1"]); gnd(*j2["2"]); label("RFOUT",c11["2"][0]+1.27,OY)

# ================= bias drivers =================
BY=74*g
text("BIAS DRIVERS: CTRL 0-3.3V (STM32 DAC or PWM) -> RC 16Hz -> LM358 x4 -> 1k/100nF -> BIASn (0-13.2V @ VB=15V)",25.4,BY-22.86,2.0,True)
text("Drive both stages from one DAC for a single-knob 360deg shifter, or drive CTRL1/CTRL2 separately.",25.4,BY-18.42)
def channel(n,Xo,unit,refs):
    rin,rpd,rf,rg,riso,cf,cb=refs; ctrl=f"CTRL{n}"; bias=f"BIAS{n}"
    pins=place("U1","Amplifier_Operational:LM2904",Xo,BY,0,unit=unit,fields=((Xo-2.54,BY-7.62),(Xo+2.54,BY-7.62),"left"))
    ip=[k for k in pins if PART["U1"]["pins"][k].endswith("_P")][0]; im=[k for k in pins if PART["U1"]["pins"][k].endswith("_N")][0]; o=[k for k in pins if PART["U1"]["pins"][k].startswith("OUT")][0]
    P=pins[ip]; M=pins[im]; O=pins[o]
    # input: CTRL -> Rin -> +in, Cf to GND, Rpd at CTRL
    nC=(Xo-12*g,P[1]); nP=(Xo-6*g,P[1])
    r=place(rin,"Device:R_Small",Xo-9*g,P[1],90,fields="h"); wire(nC,r["1"]); wire(r["2"],nP,P)
    c=place(cf,"Device:C_Small",nP[0],P[1]+4*g,0); wire(nP,c["1"]); gnd(*c["2"]); junc(*nP)
    rp=place(rpd,"Device:R_Small",nC[0],P[1]+4*g,0); wire(nC,rp["1"]); gnd(*rp["2"]); junc(*nC)
    wire(nC,(nC[0]-3*g,nC[1])); label(ctrl,nC[0]-3*g,nC[1],180,glob=True)
    # feedback
    nN=(M[0]-g,M[1]+3*g); wire(M,(nN[0],M[1]),nN)
    rgp=place(rg,"Device:R_Small",nN[0],nN[1]+3*g,0); wire(nN,rgp["1"]); gnd(*rgp["2"])
    rfp=place(rf,"Device:R_Small",Xo+2*g,nN[1],270,fields="h"); wire(nN,rfp["2"]); junc(*nN)
    nO=(Xo+6*g,O[1]); wire(rfp["1"],(nO[0],nN[1]),nO); wire(O,nO); junc(*nO)
    ri=place(riso,"Device:R_Small",nO[0]+3*g,O[1],90,fields="h"); wire(nO,ri["1"])
    nB=(nO[0]+6*g,O[1]); wire(ri["2"],nB)
    cbp=place(cb,"Device:C_Small",nB[0],nB[1]+3*g,0); wire(nB,cbp["1"]); gnd(*cbp["2"]); junc(*nB)
    wire(nB,(nB[0]+3*g,nB[1])); label(bias,nB[0]+3*g,nB[1],0)
channel(1,40*g,1,("R3","R4","R5","R6","R7","C12","C13"))
channel(2,95*g,2,("R8","R9","R10","R11","R12","C14","C15"))
# power unit + decoupling
pu=place("U1","Amplifier_Operational:LM2904",130*g,BY,0,unit=3,fields=((130*g+2.54,BY-2.54),(130*g+2.54,BY+2.54),"left"))
vb=(pu["8"][0],pu["8"][1]-2*g); wire(pu["8"],vb)
q=(pu["4"][0],pu["4"][1]+2*g); wire(pu["4"],q); gnd(*q); wire(q,(q[0]+3*g,q[1])); pwr("power:PWR_FLAG",q[0]+3*g,q[1]); junc(*q)
rail=[vb]
for k,ref in enumerate(("C16","C17")):
    x=vb[0]+(4+4*k)*g; c=place(ref,"Device:C_Small",x,vb[1]+2*g,0); wire(rail[-1],(x,vb[1])); wire((x,vb[1]),c["1"]); gnd(*c["2"]); rail.append((x,vb[1]))
    junc(x,vb[1]) if k==0 else None
flag=(rail[-1][0]+3*g,vb[1]); wire(rail[-1],flag); pwr("power:PWR_FLAG",*flag)
junc(*rail[-1]); label("VB",vb[0]-3*g,vb[1],180,glob=True); wire((vb[0]-3*g,vb[1]),vb); junc(*vb)
text("VB = 12-16 V (max out ~VB-1.5 V; SMV1234 max 15 V)",vb[0]-6*g,vb[1]-4*g)
# connector
J=(40*g,BY+24*g)
jp=place("J3","Connector_Generic:Conn_01x05",J[0],J[1],0,fields=((J[0],J[1]-8.89),(J[0],J[1]+8.89),"center"))
for num in ("1","2","3","4","5"):
    a=jp[num]; b=(a[0]-3*g,a[1]); wire(a,b); net=PART["J3"]["pins"][num]
    if net=="GND": gnd(b[0],b[1],270)
    else: label(net,b[0],b[1],180,glob=True)
text("J3: STM32 / supply header",J[0]-10*g,J[1]-6*g,1.5,True)
for k in range(4): place(f"H{k+1}","Mechanical:MountingHole",(118+k*6)*g,BY+16*g,0)
# variants note
note=("Band variants (L35 = L1,L4,L7,L10 / L50 = L2,L3,L8,L9 / Csh = C2-C5,C7-C10 / Ls = L5,L6,L11,L12):\\n"
      "  LOW 470-550 MHz (default): 11n / 16n / 13p / 22n\\n  MID 548-626 MHz: 8.7n / 12n / 12p / 15n\\n  HIGH 626-710 MHz: 8.7n / 12n / 10p / 18n")
text(note,70*g,BY+22*g)
out=['(kicad_sch (version 20230121) (generator eeschema)\n',f'  (uuid {ROOT})\n','  (paper "A3")\n',
     '  (title_block (title "UHF varactor RTPS phase shifter, 2-stage (ISDB-T LO)") (date "2026-12-09") (rev "0.2") (comment 1 "Default build: LOW band 470-550 MHz"))\n',
     '  (lib_symbols\n']+["    "+b.replace("\n","\n  ")+"\n" for b,_ in LIB.values()]+['  )\n']+items+['  (sheet_instances (path "/" (page "1")))\n)\n']
open(OUT,"w").write("".join(out)); print("ok")
