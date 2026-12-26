(()=>{try{
const el=document.getElementById('auth-scene'), renderer=new THREE.WebGLRenderer({alpha:true,antialias:true});
el.append(renderer.domElement);renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));const scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(36,1,.1,100);
const world=new THREE.Group();scene.add(world);
function box(w,h,d,x,y,z,color){let m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),new THREE.MeshStandardMaterial({color,roughness:.8}));m.position.set(x,y,z);world.add(m)}
box(9,.4,16,0,-.3,0,0x233a3d);box(4,.08,16,0,0,0,0x363e44);box(.1,.02,16,-1.85,.06,0,0xcce0d5);box(.1,.02,16,1.85,.06,0,0xcce0d5);
for(let z=-7;z<=7;z+=2)box(.09,.02,.8,0,.06,z,0xebcc7b);
for(let z=-6;z<=6;z+=4){let x=z%3>0?2.8:-2.8;box(.07,1.5,.07,x,.8,z,0x92acb7);let m=new THREE.Mesh(new THREE.IcosahedronGeometry(.27,1),new THREE.MeshStandardMaterial({color:z===2?0xffb970:0x6af0ba,emissive:z===2?0xffb970:0x6af0ba,emissiveIntensity:.7}));m.position.set(x,1.7,z);world.add(m)}
box(1.3,.48,2.4,.95,.32,-2,0x5ce3b0);box(1.05,.4,1.2,.95,.72,-2.2,0xa7d5d1);
scene.add(new THREE.HemisphereLight(0xe0ffff,0x183130,2));let l=new THREE.DirectionalLight(0xcefaff,2);l.position.set(4,8,5);scene.add(l);
camera.position.set(15,15,18);camera.lookAt(0,0,0);
const resize=()=>{renderer.setSize(el.clientWidth,el.clientHeight,false);camera.aspect=el.clientWidth/el.clientHeight;camera.updateProjectionMatrix()};new ResizeObserver(resize).observe(el);resize();
const still=matchMedia('(prefers-reduced-motion: reduce)').matches;function animate(){requestAnimationFrame(animate);if(!still)world.rotation.y=Math.sin(performance.now()/3500)*.25;renderer.render(scene,camera)}animate()
}catch{}})();
