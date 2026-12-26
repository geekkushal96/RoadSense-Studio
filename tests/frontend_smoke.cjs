// Offline test of real Three.js geometry and selection logic. No GPU or browser needed.
const assert=require('node:assert/strict');const fs=require('node:fs');const vm=require('node:vm');
const THREE=require('../roads/static/vendor/three.min.js');
class Element{
 constructor(){this.children=[];this.value='1';this.clientWidth=800;this.clientHeight=400;this.dataset={};this.style={};this.classList={toggle(){}}}
 append(...children){this.children.push(...children)}
 replaceChildren(...children){this.children=children}
 addEventListener(name,fn){this[name]=fn}
}
class StubRenderer{
 constructor(){this.domElement=new Element()}
 setPixelRatio(){}setClearColor(){}setSize(){}render(scene){assert(scene.isScene)}
}
const routes=[{id:1,name:'Test A',demo:true,points:[{kind:'Clear',severity:0,lat:18.5,lng:73.8},{kind:'Pothole',severity:2,lat:18.6,lng:73.9}]},{id:2,name:'Test B',demo:true,points:[{kind:'Crack',severity:3,lat:18.8,lng:73.9}]}];
const ids={};for(const id of ['scene','route-select','point-info','prev','next','zoom-in','zoom-out','reset','data'])ids[id]=new Element();
ids.data.textContent=JSON.stringify(routes);
const cards=[new Element(),new Element()];cards[0].dataset.route='1';cards[1].dataset.route='2';
const document={getElementById:id=>ids[id],querySelectorAll:()=>cards,createElement:()=>new Element()};
const ctx={THREE:{...THREE,WebGLRenderer:StubRenderer},document,matchMedia:()=>({matches:true}),devicePixelRatio:1,ResizeObserver:class{observe(){}},requestAnimationFrame(){},console,Math};
vm.runInNewContext(fs.readFileSync('roads/static/scene.js','utf8'),ctx);
assert.match(ids['point-info'].children[0].textContent,/Clear/);
ids.next.onclick();assert.match(ids['point-info'].children[0].textContent,/Pothole/);
cards[1].onclick();assert.equal(ids['route-select'].value,'2');assert.match(ids['point-info'].children[0].textContent,/Crack/);
console.log('Three.js geometry and checkpoint selection smoke test passed (mock renderer).');
