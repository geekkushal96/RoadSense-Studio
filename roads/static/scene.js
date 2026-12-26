(() => {
"use strict";
const items=JSON.parse(document.getElementById("data").textContent), el=document.getElementById("scene"), select=document.getElementById("route-select"), info=document.getElementById("point-info");
const textNode=(tag,text)=>{const x=document.createElement(tag);x.textContent=text;return x};
let renderer,scene,camera,group,pins=[],angle=.62,pitch=.68,dist=55,selected=0,route,display=[],start=null,dragged=false,resize,car,roadCurve;
let playing=true,driveTime=.07,lastFrame=0;
const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
function describe(){
 const p=display[selected];
 info.replaceChildren();
 if(!p){info.append(textNode("strong","No rated GPS checkpoints"),textNode("p","Upload footage with GPS and confirm observations."));return}
 info.append(textNode("strong",`Checkpoint ${selected+1} of ${display.length} · ${p.kind}`),textNode("p",`Severity ${p.severity}/3 · ${p.lat.toFixed(4)}, ${p.lng.toFixed(4)}${route.demo?" · Fictional example":""}`));
 pins.forEach((m,i)=>{m.scale.setScalar(i===selected?1.35:1);});
}
function change(i){selected=Math.max(0,Math.min(display.length-1,i));describe()}
function disposeGroup(g){g.traverse(o=>{if(o.geometry)o.geometry.dispose();if(o.material){[].concat(o.material).forEach(m=>{if(m.map)m.map.dispose();m.dispose()})}});scene.remove(g)}
function mesh(geo,color,x,y,z,rough=.8,metalness=0){const m=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({color,roughness:rough,metalness}));m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;group.add(m);return m}
function build(){
 route=items.find(r=>String(r.id)===select.value)||items[0];display=route.points;selected=0;
 document.querySelectorAll(".route-card").forEach(c=>c.classList.toggle("active",c.dataset.route===String(route.id)));
 if(!renderer){describe();return}
 if(group)disposeGroup(group);group=new THREE.Group();scene.add(group);pins=[];
 // Stylized road, deliberately independent of geographic shape or actual elevation.
 const curve=new THREE.CatmullRomCurve3([new THREE.Vector3(-5,0,-18),new THREE.Vector3(1.5,0,-9),new THREE.Vector3(-2.5,0,2),new THREE.Vector3(3.3,0,11),new THREE.Vector3(0,0,18)]);roadCurve=curve;driveTime=.06;
 const roadWidth=4.2, segments=90;
 function strip(width,y,color,offset=0){
  const v=[],idx=[];
  for(let i=0;i<=segments;i++){
    const t=i/segments,p=curve.getPoint(t),d=curve.getTangent(t),n=new THREE.Vector3(-d.z,0,d.x);
    for(const sign of [-1,1]){const q=p.clone().addScaledVector(n,sign*width/2+offset);v.push(q.x,y,q.z)}
    if(i<segments){const a=i*2;idx.push(a,a+1,a+2,a+1,a+3,a+2)}
  }
  const g=new THREE.BufferGeometry();g.setAttribute("position",new THREE.Float32BufferAttribute(v,3));g.setIndex(idx);g.computeVertexNormals();const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color,side:THREE.DoubleSide,roughness:.95}));m.receiveShadow=true;group.add(m);
 }
 // Raised terrain tile with carved road corridor. Elevation is illustrative.
 mesh(new THREE.BoxGeometry(27,.9,40),0x122b36,0,-.65,0);
 mesh(new THREE.BoxGeometry(26.6,.08,39.6),0x315b63,0,-.16,0);
 const terrain=new THREE.PlaneGeometry(26.5,39.5,55,80);terrain.rotateX(-Math.PI/2);
 const pos=terrain.attributes.position, colors=[];const terrainColor=new THREE.Color();
 function ground(x,z){
   // Nearest distance from road curve; no hills inside the shoulder.
   let near=100;for(let j=0;j<=40;j++){const q=curve.getPoint(j/40);near=Math.min(near,Math.hypot(x-q.x,z-q.z))}
   let edge=Math.max(0,Math.min(1,(near-3.05)/5));
   return -.12+edge*(.28+1.9*(.45+.35*Math.sin(x*.55+z*.22)+.2*Math.cos(z*.45-x*.7)));
 }
 for(let i=0;i<pos.count;i++){
   const x=pos.getX(i),z=pos.getZ(i),y=ground(x,z);pos.setY(i,y);
   terrainColor.set(y>.95?0x41645e:y>.2?0x315752:0x243f47);
   terrainColor.multiplyScalar(.91+.09*Math.sin(x*3.4+z*4.6));colors.push(terrainColor.r,terrainColor.g,terrainColor.b)
 }
 terrain.setAttribute("color",new THREE.Float32BufferAttribute(colors,3));terrain.computeVertexNormals();const land=new THREE.Mesh(terrain,new THREE.MeshStandardMaterial({vertexColors:true,roughness:1}));land.receiveShadow=true;group.add(land);
 // Road layers, luminous boundary, and lane lines.
 strip(5.5,.012,0x526b70);strip(5.1,.024,0x7c8b86);strip(roadWidth,.035,0x394854);strip(.07,.056,0xdce8e2,-1.94);strip(.07,.056,0xdce8e2,1.94);
 strip(.055,.06,0x62cbbd,-2.56);strip(.055,.06,0x62cbbd,2.56);
 for(let i=0;i<40;i+=2){let t=(i+.5)/40,p=curve.getPoint(t),d=curve.getTangent(t);const m=mesh(new THREE.BoxGeometry(.09,.012,.7),0xdac07e,p.x,.065,p.z);m.rotation.y=Math.atan2(d.x,d.z)}
 // Use ordinal placement, sample at most 34 markers visually while allowing all to be browsed.
 const visible=new Set(Array.from({length:Math.min(34,display.length)},(_,i)=>Math.round(i*(display.length-1)/Math.max(1,Math.min(34,display.length)-1))));
 display.forEach((p,i)=>{
  if(!visible.has(i)){pins.push(new THREE.Object3D());return}
  const t=display.length===1?.5:.05+.9*i/(display.length-1),a=curve.getPoint(t),d=curve.getTangent(t),n=new THREE.Vector3(-d.z,0,d.x);
  const side=i%2?1:-1, loc=a.clone().addScaledVector(n,2.55*side), color=p.severity>=3?0xff665d:p.severity?0xffbd73:0x64efb5;
  const pin=new THREE.Group();group.add(pin);pin.position.set(loc.x,0,loc.z);
  const pole=new THREE.Mesh(new THREE.CylinderGeometry(.045,.045,1.8,8),new THREE.MeshStandardMaterial({color:0xc2d6d5}));pole.position.y=.9;pin.add(pole);
  const ball=new THREE.Mesh(new THREE.SphereGeometry(.30,16,12),new THREE.MeshStandardMaterial({color,emissive:color,emissiveIntensity:.65,roughness:.4}));ball.position.y=2;ball.userData.index=i;pin.add(ball);
  const halo=new THREE.Mesh(new THREE.TorusGeometry(.41,.022,8,32),new THREE.MeshBasicMaterial({color,transparent:true,opacity:.7}));halo.position.y=2;halo.rotation.x=Math.PI/2;pin.add(halo);
  // Number plaque for visually drawn checkpoints (real data remains in inspector).
  const badge=document.createElement("canvas");
  if(typeof badge.getContext==="function"){badge.width=128;badge.height=64;const ctx=badge.getContext("2d");if(ctx){ctx.fillStyle="#132739";ctx.fillRect(0,0,128,64);ctx.strokeStyle="#89eddc";ctx.lineWidth=4;ctx.strokeRect(2,2,124,60);ctx.font="bold 32px system-ui";ctx.fillStyle="#f4fffb";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(String(i+1),64,32);const tex=new THREE.CanvasTexture(badge);const plaque=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,transparent:true}));plaque.position.y=2.85;plaque.scale.set(1.35,.67,1);pin.add(plaque)}}
  const ring=new THREE.Mesh(new THREE.TorusGeometry(.45,.045,8,24),new THREE.MeshStandardMaterial({color,emissive:color,emissiveIntensity:.4}));ring.rotation.x=Math.PI/2;ring.position.y=.1;pin.add(ring);pins.push(pin);
  if(p.kind==="Pothole"){const hole=mesh(new THREE.CircleGeometry(.43,20),0x141b20,a.x+n.x*.6,.075,a.z+n.z*.6);hole.rotation.x=-Math.PI/2;hole.scale.set(1.35,.7,1)}
  if(p.kind==="Crack"){const crack=mesh(new THREE.BoxGeometry(.06,.015,1.2),0x101b21,a.x,.07,a.z);crack.rotation.y=.5}
 });
 // Sparse stylized roadside trees, for spatial context.
 for(let i=0;i<47;i++){
  let z=-18+(i%23)*1.65,x=(i%2?-1:1)*(7.3+Math.sin(i*5)*1.6+(i%4)*.7),y=ground(x,z),h=.65+(i%5)*.18;
  mesh(new THREE.CylinderGeometry(.065,.10,h,6),0x655749,x,y+h/2,z);
  mesh(new THREE.ConeGeometry(.45+h*.22,h*1.4,8),i%3===0?0x4f796d:0x315b56,x,y+h*1.4,z);
  mesh(new THREE.ConeGeometry(.38+h*.15,h,8),0x3e6c65,x,y+h*1.95,z);
 }
 // Small roadway guidance signs, lane guard posts and animated instrumented vehicle.
 for(let i=0;i<17;i++){
  const t=(i+.25)/17,p=curve.getPoint(t),d=curve.getTangent(t),n=new THREE.Vector3(-d.z,0,d.x);
  for(const k of [-1,1]){const q=p.clone().addScaledVector(n,k*2.62);mesh(new THREE.BoxGeometry(.09,.34,.13),0xc9ded8,q.x,.17,q.z)}
 }
 car=new THREE.Group();group.add(car);
 function carpart(g,c,x,y,z,m=.1){const part=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:c,roughness:.31,metalness:m}));part.position.set(x,y,z);part.castShadow=true;car.add(part);return part}
 carpart(new THREE.BoxGeometry(.96,.34,1.85),0x66e2c4,0,.32,0,.45);
 carpart(new THREE.BoxGeometry(.72,.34,.90),0x40616f,0,.66,-.13,.4);
 carpart(new THREE.BoxGeometry(.58,.055,.45),0x9de8eb,0,.865,-.12,.1);
 carpart(new THREE.BoxGeometry(.15,.1,.09),0xe0fffc,-.32,.35,.94);carpart(new THREE.BoxGeometry(.15,.1,.09),0xe0fffc,.32,.35,.94);
 for(const x of [-.48,.48])for(const z of [-.56,.56]){const w=carpart(new THREE.CylinderGeometry(.18,.18,.13,14),0x10171d,x,.18,z,.2);w.rotation.z=Math.PI/2}
 const scan=new THREE.Mesh(new THREE.TorusGeometry(.70,.026,8,40),new THREE.MeshBasicMaterial({color:0x99f7df,transparent:true,opacity:.85}));scan.rotation.x=Math.PI/2;scan.position.y=.08;car.add(scan);
 car.userData.scan=scan;
 describe();
}
function updateCamera(){if(!renderer)return;camera.position.set(Math.sin(angle)*Math.cos(pitch)*dist,Math.sin(pitch)*dist,Math.cos(angle)*Math.cos(pitch)*dist);camera.lookAt(0,0,0)}
try{
 renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.setClearColor(0x122332);if(renderer.shadowMap){renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap}el.replaceChildren(renderer.domElement);
 scene=new THREE.Scene();scene.fog=new THREE.Fog(0x122332,70,100);
 camera=new THREE.PerspectiveCamera(42,1,.1,200);
 scene.add(new THREE.HemisphereLight(0xd5f2ff,0x30485b,2.7));
 const light=new THREE.DirectionalLight(0xbbefff,2.1);light.position.set(-12,25,10);light.castShadow=true;light.shadow.mapSize.set(1024,1024);Object.assign(light.shadow.camera,{left:-25,right:25,top:25,bottom:-25,near:1,far:85});scene.add(light);const rim=new THREE.DirectionalLight(0x78e0c6,1.4);rim.position.set(17,10,-18);scene.add(rim);
 resize=()=>{const w=el.clientWidth,h=el.clientHeight;if(w&&h){renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();updateCamera();renderer.render(scene,camera)}};
 new ResizeObserver(resize).observe(el);
 const c=renderer.domElement,ray=new THREE.Raycaster();
 c.addEventListener("pointerdown",e=>{start=[e.clientX,e.clientY];dragged=false;c.setPointerCapture(e.pointerId)});
 c.addEventListener("pointermove",e=>{if(!start)return;const dx=e.clientX-start[0],dy=e.clientY-start[1];if(Math.abs(dx)+Math.abs(dy)>2)dragged=true;angle-=dx*.01;pitch=Math.min(1.35,Math.max(.18,pitch+dy*.009));start=[e.clientX,e.clientY]});
 c.addEventListener("pointerup",e=>{if(!dragged){const b=c.getBoundingClientRect();ray.setFromCamera(new THREE.Vector2((e.clientX-b.left)/b.width*2-1,-(e.clientY-b.top)/b.height*2+1),camera);const hit=ray.intersectObjects(pins,true).find(h=>h.object.userData.index!==undefined);if(hit)change(hit.object.userData.index)}start=null});
 c.addEventListener("pointercancel",()=>{start=null});
 c.addEventListener("wheel",e=>{e.preventDefault();dist=Math.max(19,Math.min(85,dist+e.deltaY*.035))},{passive:false});
 const frame=(now=0)=>{requestAnimationFrame(frame);const delta=lastFrame?Math.min(50,now-lastFrame):0;lastFrame=now;
 if(car&&roadCurve){if(playing)driveTime=(driveTime+delta*.000055)%1;const pos=roadCurve.getPoint(driveTime),d=roadCurve.getTangent(driveTime);car.position.set(pos.x-d.z*.90,.03,pos.z+d.x*.90);car.rotation.y=Math.atan2(d.x,d.z);if(car.userData.scan)car.userData.scan.scale.setScalar(1+(playing?.17*Math.sin(now/240):0))}
 updateCamera();renderer.render(scene,camera)};frame();
}catch(e){renderer=null;el.replaceChildren(textNode("div","3D mode requires WebGL. Use the checkpoint controls and GPS overview."));el.firstChild.className="webgl-fallback"}
select.addEventListener("change",build);
document.querySelectorAll(".route-card").forEach(c=>c.onclick=()=>{select.value=c.dataset.route;build()});
document.getElementById("prev").onclick=()=>change(selected-1);document.getElementById("next").onclick=()=>change(selected+1);
document.getElementById("zoom-in").onclick=()=>{dist=Math.max(19,dist-6)};document.getElementById("zoom-out").onclick=()=>{dist=Math.min(85,dist+6)};document.getElementById("reset").onclick=()=>{angle=.62;pitch=.68;dist=55};
const toggle=document.getElementById("drive-mode");if(toggle){
 if(reduced){playing=false;toggle.textContent="▶ Animate vehicle";toggle.setAttribute("aria-pressed","false")}
 toggle.onclick=()=>{playing=!playing;toggle.textContent=playing?"⏸ Pause animation":"▶ Animate vehicle";toggle.setAttribute("aria-pressed",String(playing))};
}
build();
})();
