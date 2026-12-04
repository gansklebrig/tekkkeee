# -*- coding: utf-8 -*-
"""Baut die Skizze skizze.svg des Ruhebilds (Teich + Boxenwand). Nur Vorlage für Lage, Maße und Farben –
die echte Zeichnung gehört in pygame (Tekk-Maschine) bzw. Canvas (Handy-App). Aufruf: python3 skizze_bauen.py"""
import os
import random
R=random.Random(11)
GOLD="#e8b04a"; KAB="#24201b"; RAND="#3a2e24"; SCHWARZ="#0b0908"
o=[]; front=[]
def kab(x,y,w,h): o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="2" fill="{KAB}" stroke="{RAND}" stroke-width="0.6"/>')
def woofer(cx,cy,r):
    o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{SCHWARZ}" stroke="{RAND}"/><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*0.66:.1f}" fill="none" stroke="{GOLD}" stroke-width="0.6"/><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max(1.5,r*0.27):.1f}" fill="#2a221b"/>')
def horn(x,y,w,h):
    o.append(f'<path d="M{x+3:.1f} {y+2:.1f} L{x+w-3:.1f} {y+2:.1f} L{x+w-w*0.22:.1f} {y+h-2:.1f} L{x+w*0.22:.1f} {y+h-2:.1f} Z" fill="{SCHWARZ}" stroke="{GOLD}" stroke-width="0.6"/>')
BODEN=171
def stapel(x,w,teile):
    y=BODEN; tops=[]
    for t in teile:
        art,h=t[0],t[1]; ein=t[2] if len(t)>2 else 0
        xx,ww=x+ein,w-2*ein
        y-=h; kab(xx,y,ww,h)
        cx,cy=xx+ww/2,y+h/2
        if art=="sub": woofer(cx,cy,min(ww,h)/2-4)
        elif art=="sub2":
            r=min(ww/2,h)/2-3; woofer(xx+ww/4,cy,r); woofer(xx+3*ww/4,cy,r)
        elif art=="riese": woofer(cx,cy,min(ww,h)/2-5)
        elif art=="mid": woofer(cx,cy,min(ww,h)/2-3)
        elif art=="line":
            n=int(ww//11); 
            for i in range(n): woofer(xx+ww*(i+0.5)/n,cy,min(ww/n,h)/2-1.5)
        elif art=="horn": horn(xx,y,ww,h)
        elif art=="mhm":   # Mitte: Horn zwischen zwei Mitteltönern
            r=h/2-3; woofer(xx+r+4,cy,r); woofer(xx+ww-r-4,cy,r); horn(xx+2*r+8,y,ww-4*r-16,h)
        y-=1.5
    return (x+w/2,y+1.5)
tops=[]
tops.append(stapel(6,34,[("sub",36),("line",10),("line",10),("line",10),("mid",18),("horn",12)]))
tops.append(stapel(42,40,[("sub",44),("sub",44),("mid",22),("horn",14)]))
tops.append(stapel(84,42,[("sub2",30),("sub",44),("mid",20),("horn",12,3)]))
tops.append(stapel(128,124,[("riese",96),("mhm",30,6),("horn",14,30)]))
tops.append(stapel(254,42,[("sub",44),("sub2",30),("mid",20),("horn",12,3)]))
tops.append(stapel(298,40,[("sub",44),("sub",44),("horn",14),("mid",18,6)]))
tops.append(stapel(340,34,[("sub",34),("mid",18),("line",10),("line",10),("horn",12)]))
wand="".join(o); o.clear()



R = random.Random(5)


o=['<svg width="100%" viewBox="0 0 380 250" role="img"><title>Ruhebild mit abwechslungsreicher Boxenwand</title><desc>Nächtlicher Teich mit Ente und Frosch vor einer bunt gemischten Boxenwand mit einem riesigen Sub in der Mitte, umringt von unterschiedlich hohen Stapeln, eingewachsen in Schilf und Efeu, mit Lichterkette, Discokugel, Kerze und funkelnden Sternen.</desc>',
   '<rect x="0" y="0" width="380" height="250" fill="#0b0908"/>']
# Sterne, einige funkeln
for i in range(18):
    x=R.uniform(8,372); y=R.uniform(4,60)
    # nicht hinter die Boxen (grob): nur über den jeweiligen Stapel-Oberkanten
    hoehe=min((t[1] for t in tops if abs(t[0]-x)<30), default=80)
    if y>hoehe-6: y=R.uniform(4,max(6,hoehe-8))
    r=R.choice([0.7,0.9,1.1,1.3])
    dur=R.uniform(2.5,6.5); beg=R.uniform(0,4)
    o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#e8d6a8" opacity="0.5"><animate attributeName="opacity" values="0.25;0.9;0.25" dur="{dur:.1f}s" begin="{beg:.1f}s" repeatCount="indefinite"/></circle>')
o.append('<circle cx="352" cy="16" r="8" fill="#e8d6a8"/><circle cx="356" cy="14" r="6.5" fill="#0b0908"/>')
o.append(wand)
# Boden + Teich
o.append('<rect x="0" y="171" width="380" height="79" fill="#1a140f"/><path d="M0 171 L380 171" stroke="#3a2e24" stroke-width="1"/>')
o.append('<ellipse cx="190" cy="214" rx="150" ry="24" fill="#1f2a1c"/><ellipse cx="190" cy="214" rx="96" ry="13" fill="none" stroke="#2f3d29" stroke-width="1"/>')
o.append('<ellipse cx="105" cy="221" rx="14" ry="4.5" fill="#3b5530"/><ellipse cx="275" cy="222" rx="12" ry="4" fill="#3b5530"/><circle cx="275" cy="219" r="3" fill="#ff6096"/><ellipse cx="240" cy="210" rx="6" ry="2" fill="none" stroke="#3b5530" stroke-width="0.6"/>')
o.append('<g transform="translate(185 202)"><ellipse cx="0" cy="6" rx="14" ry="7" fill="#e8b04a"/><circle cx="11" cy="-3" r="6" fill="#e8b04a"/><path d="M16 -3 L22 -1 L16 1 Z" fill="#ff9000"/><circle cx="12" cy="-4" r="1" fill="#0b0908"/></g>')
# Lichterkette zwischen den Stapel-Spitzen
farben=["#e8b04a","#ff6096","#ff9000","#f5d90a","#3dd68c"]; k=0
for (x1,y1),(x2,y2) in zip(tops,tops[1:]):
    mx=(x1+x2)/2; my=max(y1,y2)+12
    o.append(f'<path d="M{x1:.1f} {y1:.1f} Q{mx:.1f} {my:.1f} {x2:.1f} {y2:.1f}" stroke="#5a4a36" stroke-width="0.8" fill="none"/>')
    for t in (0.25,0.5,0.75):
        x=(1-t)**2*x1+2*t*(1-t)*mx+t*t*x2; y=(1-t)**2*y1+2*t*(1-t)*my+t*t*y2
        o.append(f'<circle cx="{x:.1f}" cy="{y+1.6:.1f}" r="1.7" fill="{farben[k%5]}"/>'); k+=1
# Discokugel auf Stab über der Mitte
cx,cy=tops[3]
o.append(f'<path d="M{cx} {cy} L{cx} {cy-6}" stroke="#5a4a36" stroke-width="0.8"/><circle cx="{cx}" cy="{cy-10}" r="4.5" fill="#a69a8a"/><path d="M{cx-4.5} {cy-10} L{cx+4.5} {cy-10} M{cx} {cy-14.5} L{cx} {cy-5.5} M{cx-3.2} {cy-13} L{cx+3.2} {cy-7}" stroke="#5a4a36" stroke-width="0.5"/>')
# Topfpflanze auf Stapel 2, Kerze + Falter auf Stapel 6
px,py=tops[1]
o.append(f'<path d="M{px-5} {py} L{px+5} {py} L{px+4} {py-7} L{px-4} {py-7} Z" fill="#a0522d"/><path d="M{px} {py-7} Q{px-7} {py-15} {px-3} {py-19} M{px} {py-7} Q{px+6} {py-14} {px+4} {py-20} M{px} {py-7} L{px} {py-17}" stroke="#3dd68c" stroke-width="1.4" fill="none"/>')
kx,ky=tops[5]
o.append(f'<rect x="{kx-2.5}" y="{ky-9}" width="5" height="9" fill="#f3e9d8"/><path d="M{kx} {ky-14} Q{kx+2} {ky-11} {kx} {ky-9} Q{kx-2} {ky-11} {kx} {ky-14} Z" fill="#ff9000"/><path d="M{kx+6} {ky-14} l-3 -2 l0 4 z M{kx+6} {ky-14} l3 -2 l0 4 z" fill="#a69a8a"/>')
# Aufkleber: Herz (Stapel 2 unten), Stern (Riese), 161 (Stapel 5 unten)
o.append('<path d="M47 133 l-3.2 -3.2 a1.9 1.9 0 0 1 3.2 -2.3 a1.9 1.9 0 0 1 3.2 2.3 z" fill="#ff6096"/>')
sx,sy=137,84
o.append(f'<path d="M{sx} {sy-4} L{sx+1.2} {sy-1.2} L{sx+4} {sy-1} L{sx+1.8} {sy+1} L{sx+2.5} {sy+4} L{sx} {sy+2.3} L{sx-2.5} {sy+4} L{sx-1.8} {sy+1} L{sx-4} {sy-1} L{sx-1.2} {sy-1.2} Z" fill="#f5d90a"/>')
x,y=257,129
o.append(f'<g transform="rotate(-6 {x+7} {y+3})"><rect x="{x}" y="{y}" width="15" height="7" rx="1" fill="#3a2e24"/><g stroke="#a69a8a" stroke-width="0.7" fill="none"><path d="M{x+3} {y+1.3} L{x+3} {y+5.7}"/><path d="M{x+9.2} {y+1.3} Q{x+6} {y+2} {x+6.2} {y+4.2} Q{x+6.6} {y+5.8} {x+7.8} {y+5.6} Q{x+9} {y+5.2} {x+8.6} {y+4} Q{x+8} {y+3} {x+6.3} {y+3.8}"/><path d="M{x+12} {y+1.3} L{x+12} {y+5.7}"/></g></g>')
o.append('<circle cx="246" cy="166" r="1.8" fill="#f2a33a"/>')
# Efeu
def efeu(x, y0, y1, s):
    p=f'M{x} {y0}'; y=y0; L=[]
    while y>y1:
        y-=8; dx=R.uniform(-3,3); p+=f' Q{x+s*4} {y+4} {x+dx:.1f} {y}'
        L.append(f'<ellipse cx="{x+dx+s*3:.1f}" cy="{y:.1f}" rx="2.6" ry="1.6" fill="#3b5530"/><ellipse cx="{x+dx-s*2:.1f}" cy="{y+4:.1f}" rx="2.2" ry="1.4" fill="#4d6b3a"/>')
    return f'<path d="{p}" stroke="#2f3d29" stroke-width="0.8" fill="none"/>'+"".join(L)
o.append(efeu(7,171,90,1)); o.append(efeu(373,171,100,-1)); o.append(efeu(130,171,118,1)); o.append(efeu(250,171,140,-1))
# Gras und Schilf vor den Boxen
for x0 in range(3,380,6):
    if R.random()<0.6:
        h=R.uniform(7,24) if R.random()<0.8 else R.uniform(26,42); lean=R.uniform(-5,5)
        col=R.choice(["#3b5530","#2f3d29","#4d6b3a","#5a4a2a"])
        o.append(f'<path d="M{x0} 178 Q{x0+lean/2:.1f} {178-h/2:.1f} {x0+lean:.1f} {178-h:.1f}" stroke="{col}" stroke-width="1.6" fill="none"/>')
for x,h in ((38,40),(112,30),(268,34),(334,46)):
    o.append(f'<path d="M{x} 180 L{x+1} {180-h}" stroke="#5a4a2a" stroke-width="1.2" fill="none"/><rect x="{x-1.6}" y="{180-h-2}" width="4.2" height="10" rx="2" fill="#7a4a24"/>')
o.append('<ellipse cx="160" cy="176" rx="16" ry="9" fill="#2f3d29"/><ellipse cx="170" cy="172" rx="10" ry="7" fill="#3b5530"/><ellipse cx="151" cy="173" rx="8" ry="6" fill="#3b5530"/><ellipse cx="300" cy="177" rx="13" ry="7" fill="#2f3d29"/><ellipse cx="292" cy="173" rx="8" ry="6" fill="#3b5530"/><ellipse cx="72" cy="177" rx="11" ry="6" fill="#2f3d29"/>')
o.append('<path d="M14 236 L11 196 M21 238 L24 192 M30 234 L28 200 M352 236 L355 194 M360 238 L358 198 M367 234 L370 202" stroke="#5a4a2a" stroke-width="2" fill="none"/>')
# Frosch
fx,fy=58,206
o.append(f'<ellipse cx="{fx}" cy="{fy}" rx="7" ry="4.5" fill="#4d8a3a"/><circle cx="{fx-3.5}" cy="{fy-4}" r="2.3" fill="#4d8a3a"/><circle cx="{fx+3.5}" cy="{fy-4}" r="2.3" fill="#4d8a3a"/><circle cx="{fx-3.5}" cy="{fy-4.3}" r="1" fill="#0b0908"/><circle cx="{fx+3.5}" cy="{fy-4.3}" r="1" fill="#0b0908"/><path d="M{fx-3} {fy-0.5} Q{fx} {fy+1.5} {fx+3} {fy-0.5}" stroke="#2f3d29" stroke-width="0.6" fill="none"/><ellipse cx="{fx-6}" cy="{fy+3}" rx="3" ry="1.4" fill="#3b6a2c"/><ellipse cx="{fx+6}" cy="{fy+3}" rx="3" ry="1.4" fill="#3b6a2c"/>')
# Glühwürmchen (sanft pulsierend)
for x,y in ((90,190),(240,186),(320,196),(30,160),(205,180),(350,150),(120,150)):
    d=R.uniform(2,4)
    o.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#f5d90a" opacity="0.18"/><circle cx="{x}" cy="{y}" r="1" fill="#f5d90a"><animate attributeName="opacity" values="0.3;1;0.3" dur="{d:.1f}s" repeatCount="indefinite"/></circle>')
o.append('</svg>')
s="".join(o); open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "skizze.svg"), "w", encoding="utf-8").write(s); print(len(s))
