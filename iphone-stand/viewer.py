"""Write out/viewer.html: interactive three.js view of the stand with a bare or cased phone."""
import base64
import math

import stand

stl = base64.b64encode((stand.OUT / "iphone17pm_stand.stl").read_bytes()).decode()
src = f'Uint8Array.from(atob("{stl}"),ch=>ch.charCodeAt(0)).buffer'


def ghost(name):
    w, t, r = stand.GHOSTS[name]
    return f"{w},{t},{r},{stand.seat_a(w, r):.2f}"


html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
#v{{width:100%;height:460px;border-radius:var(--radius);overflow:hidden;cursor:grab}}
.bar{{display:flex;gap:16px;align-items:center;font:13px var(--font-sans);color:var(--muted-foreground);padding:8px 0}}
label{{display:flex;gap:6px;align-items:center;cursor:pointer}}
</style></head><body><div id="v"></div>
<div class="bar"><label><input type="radio" name="ph" value="bare" checked>Bare iPhone 17 Pro Max</label><label><input type="radio" name="ph" value="case">In a case</label><label><input type="radio" name="ph" value="none">No phone</label><span>Drag to orbit, scroll to zoom</span></div>
<script type="importmap">{{"imports":{{"three":"https://unpkg.com/three@0.164.1/build/three.module.js","three/addons/":"https://unpkg.com/three@0.164.1/examples/jsm/"}}}}</script>
<script type="module">
import * as THREE from 'three';
import {{OrbitControls}} from 'three/addons/controls/OrbitControls.js';
import {{STLLoader}} from 'three/addons/loaders/STLLoader.js';
const el=document.getElementById('v');
const r=new THREE.WebGLRenderer({{antialias:true,alpha:true}});r.setPixelRatio(devicePixelRatio);
r.setSize(el.clientWidth,460);el.appendChild(r.domElement);
const s=new THREE.Scene();s.up.set(0,0,1);
const cam=new THREE.PerspectiveCamera(35,el.clientWidth/460,1,2000);cam.up.set(0,0,1);
cam.position.set(-170,-230,150);
const c=new OrbitControls(cam,r.domElement);c.target.set(0,20,55);c.enableDamping=true;
s.add(new THREE.HemisphereLight(0xffffff,0x555566,1.6));
const d=new THREE.DirectionalLight(0xffffff,1.8);d.position.set(-120,-200,260);s.add(d);
const buf={src};
const g=new STLLoader().parse(buf);g.computeVertexNormals();
s.add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({{color:0xe4ded2,roughness:.6,flatShading:true}})));
const desk=new THREE.Mesh(new THREE.CircleGeometry(160,64),new THREE.MeshStandardMaterial({{color:0x8a7a66,roughness:.9}}));
desk.position.z=-0.05;s.add(desk);
const phones={{bare:phone({ghost("bare")}),case:phone({ghost("case")})}};phones.case.visible=false;
function phone(W,T,R,A0){{
  const H={stand.PHONE_H};const sh=new THREE.Shape();
  sh.moveTo(-W/2+R,0);sh.lineTo(W/2-R,0);sh.quadraticCurveTo(W/2,0,W/2,R);sh.lineTo(W/2,H-R);
  sh.quadraticCurveTo(W/2,H,W/2-R,H);sh.lineTo(-W/2+R,H);sh.quadraticCurveTo(-W/2,H,-W/2,H-R);
  sh.lineTo(-W/2,R);sh.quadraticCurveTo(-W/2,0,-W/2+R,0);
  const geo=new THREE.ExtrudeGeometry(sh,{{depth:T,bevelEnabled:false,curveSegments:8}});
  geo.translate(0,A0,0);const m=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({{color:0x2b2f36,roughness:.35,metalness:.4,transparent:true,opacity:.85}}));
  // shape XY -> (x, up along phone), extrude depth -> toward screen
  const grp=new THREE.Group();m.rotation.x=0;grp.add(m);
  const a={math.radians(stand.ANGLE)};
  const u=new THREE.Vector3(0,Math.cos(a),Math.sin(a)),n=new THREE.Vector3(0,-Math.sin(a),Math.cos(a));
  const M=new THREE.Matrix4().makeBasis(new THREE.Vector3(1,0,0),u,n);M.setPosition(0,0,{stand.SEAT_Z});
  grp.applyMatrix4(M);s.add(grp);return grp;
}}
document.querySelectorAll('input[name=ph]').forEach(i=>i.onchange=()=>{{for(const k in phones)phones[k].visible=(i.value===k);}});
addEventListener('resize',()=>{{r.setSize(el.clientWidth,460);cam.aspect=el.clientWidth/460;cam.updateProjectionMatrix();}});
(function loop(){{c.update();r.render(s,cam);requestAnimationFrame(loop);}})();
console.log('ok tris',g.attributes.position.count/3);
</script></body></html>"""
(stand.OUT / "viewer.html").write_text(html)
print(len(html))
