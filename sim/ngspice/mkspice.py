"""Build an ngspice deck (RF part) from the KiCad netlist exported from the schematic."""
import re,sys
net=open(sys.argv[1]).read()
comps={}
for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)',net): comps[m.group(1)]=m.group(2)
nodes={}
for blk in re.split(r'\n\s*\(net ',net)[1:]:
    name=re.search(r'\(name "([^"]+)"\)',blk).group(1).lstrip("/")
    name={"GND":"0"}.get(name,re.sub(r'[^A-Za-z0-9_]','_',name))
    for r,p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)',blk): nodes[(r,p)]=name
def val(v):
    v=v.replace("nH","n").replace("pF","p").replace("uF","u").replace("nF","n")
    return v
QL=float(sys.argv[2]) if len(sys.argv)>2 else 45
CPAD=sys.argv[3] if len(sys.argv)>3 else "0.45p"
out=["* RTPS RF deck generated from KiCad netlist",
     
     ".param vb=2"]
rf_nodes=set()
for ref,v in sorted(comps.items()):
    if ref[0] not in "LCDR" or ref.startswith(("R3","R4","R5","R6","R7","R8","R9","R10","R11","R12")) : continue
    a=nodes.get((ref,"1")); b=nodes.get((ref,"2"))
    if a is None or b is None: continue
    if ref[0]=="L":
        L=float(val(v).rstrip("n"))*1e-9; rs=2*3.14159*600e6*L/QL
        out.append(f"L{ref} {a} {ref}_m {L:.4g}"); out.append(f"R{ref} {ref}_m {b} {rs:.4g}")
        rf_nodes|={a,b}
    elif ref[0]=="C":
        if ref in ("C12","C13","C14","C15","C16","C17"): continue
        out.append(f"C{ref} {a} {ref}_m {val(v)}"); out.append(f"L{ref}esl {ref}_m {ref}_n 0.35n"); out.append(f"R{ref}esr {ref}_n {b} 0.15")
        rf_nodes|={a,b}
    elif ref[0]=="D":
        # cathode = pin1 (node a), anode = pin2 (gnd); package: LS 0.7nH + CP 1.15pF across die
        # SMV1234 datasheet SPICE model: Cj = CJO/(1+V/VJ)^M (hyperabrupt, M>1 so ngspice's D model can't be used),
        # RS 0.8 ohm, CP 1.15 pF, package L 0.7 nH. Small-signal at DC bias V=vb (no DC current through 10k).
        out.append(f"L{ref}p {a} {ref}_k 0.7n"); out.append(f"R{ref}s {ref}_k {ref}_j 0.8")
        out.append(f"C{ref}j {ref}_j 0 {{8.36p/(1+vb/7.95)**3.96}}"); out.append(f"C{ref}p {ref}_k 0 1.15p")
    elif ref in ("R1","R2"):
        out.append(f"R{ref} {a} {b} 10k")
for n in sorted(rf_nodes):
    if n not in ("0","RFIN","RFOUT") and re.match(r'S\d_[ABCD]$',n): out.append(f"Cpad_{n} {n} 0 {CPAD}")
for d in ("D1","D2","D3","D4"): out.append(f"Cpv_{d} {nodes[(d,'1')]} 0 0.3p")
out+=["VB1 BIAS1 0 dc {vb}","VB2 BIAS2 0 dc {vb}",
      "VP1 RFIN 0 dc 0 ac 1 portnum 1 z0 50","VP2 RFOUT 0 dc 0 ac 1 portnum 2 z0 50"]
print("\n".join(out))
