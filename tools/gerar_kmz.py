"""Gera public/chacara-fenix.kmz: ortofoto do drone como GroundOverlay (gx:LatLonQuad), contorno do lote e setores."""
import json, re, zipfile, io, numpy as np, math, cv2
ROOT="E:/projeto chacara fenix/PROJETO-CHACARA/"
S=0.1672; CX,CY=1215,648; A=np.load("E:/Claude/chacara-sat/A.npy")
def ll(x,z):
    px,py=x/S+CX,z/S+CY; sx,sy=(A@np.array([px,py,1.0]))[:2]; n=2**17
    X=48162+sx/256; Y=71336+sy/256
    return X/n*360-180, math.degrees(math.atan(math.sinh(math.pi*(1-2*Y/n))))
data=open(ROOT+"src/data.js",encoding="utf8").read()
lot=dict(re.findall(r"(x0|x1|z0|z1):(-?[\d.]+)",re.search(r"const LOT=\{[^}]*\}",data).group(0)))
lot={k:float(v) for k,v in lot.items()}
labels=re.findall(r"\{(?:n:'([^']*)',)?t:'([^']*)',p:\[(-?[\d.]+),(-?[\d.]+)\]",data)
x0,z0,W,D=json.load(open(ROOT+"src/site-data.json"))["geo"]["orthoRect"]
quad=[ll(x0,z0+D),ll(x0+W,z0+D),ll(x0+W,z0),ll(x0,z0)]  # inferior-esq, inferior-dir, superior-dir, superior-esq da imagem
coords=" ".join(f"{a:.8f},{b:.8f},0" for a,b in quad)
ring=[ll(lot['x0'],lot['z0']),ll(lot['x1'],lot['z0']),ll(lot['x1'],lot['z1']),ll(lot['x0'],lot['z1'])]; ring.append(ring[0])
marks="".join(f"<Placemark><name>{(n+' · ') if n else ''}{t}</name><styleUrl>#ponto</styleUrl><Point><coordinates>{ll(float(x),float(z))[0]:.8f},{ll(float(x),float(z))[1]:.8f},0</coordinates></Point></Placemark>" for n,t,x,z in labels)
kml=f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2"><Document>
<name>Chácara Fênix — maquete</name>
<Style id="lote"><LineStyle><color>ff2dc0fb</color><width>3</width></LineStyle><PolyStyle><fill>0</fill></PolyStyle></Style>
<Style id="ponto"><IconStyle><scale>.8</scale><Icon><href>http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href></Icon></IconStyle></Style>
<LookAt><longitude>{ll(0,0)[0]:.7f}</longitude><latitude>{ll(0,0)[1]:.7f}</latitude><altitude>0</altitude><heading>150</heading><tilt>45</tilt><range>520</range></LookAt>
<GroundOverlay><name>Ortofoto do drone (dez/2026)</name><drawOrder>2</drawOrder><Icon><href>ortofoto.jpg</href></Icon>
<gx:LatLonQuad><coordinates>{coords}</coordinates></gx:LatLonQuad></GroundOverlay>
<Placemark><name>Limite aproximado do lote</name><styleUrl>#lote</styleUrl><Polygon><tessellate>1</tessellate><outerBoundaryIs><LinearRing><coordinates>{" ".join(f"{a:.8f},{b:.8f},0" for a,b in ring)}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
<Folder><name>Setores</name>{marks}</Folder>
</Document></kml>"""
img=cv2.imread(ROOT+"src/assets/site/ortho.jpg"); img=cv2.resize(img,(3000,1688),interpolation=cv2.INTER_AREA)
ok,buf=cv2.imencode(".jpg",img,[cv2.IMWRITE_JPEG_QUALITY,82])
with zipfile.ZipFile(ROOT+"public/chacara-fenix.kmz","w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("doc.kml",kml); z.writestr("ortofoto.jpg",buf.tobytes())
print("kmz ok", len(labels), "rotulos", ll(0,0))
