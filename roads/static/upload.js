(()=>{
const form=document.getElementById('survey-upload'), video=form.querySelector('input[name=video]'), gps=form.querySelector('input[name=gps]'),
 drop=document.getElementById('video-drop'),gpsDrop=document.getElementById('gps-drop'), selected=document.getElementById('video-selected'), player=document.getElementById('preview-video'), submit=document.getElementById('upload-submit'), errors=document.getElementById('upload-errors'), transfer=document.getElementById('transfer'), progress=document.getElementById('transfer-progress'), label=document.getElementById('transfer-label'), percent=document.getElementById('transfer-percent');
const warning=document.getElementById('video-warning'), filename=document.getElementById('video-filename'),meta=document.getElementById('video-meta');
let url=null,valid=true;
const mb=f=>f.size<1024?f.size+' B':f.size<1048576?(f.size/1024).toFixed(1)+' KB':(f.size/1048576).toFixed(2)+' MB';
function setVideo(){
 if(url){URL.revokeObjectURL(url);url=null}
 player.removeAttribute('src'); player.load();
 const f=video.files[0];valid=true;warning.textContent='';
 if(!f){selected.hidden=true;drop.classList.remove('has-file');submit.disabled=false;return}
 selected.hidden=false;drop.classList.add('has-file');filename.textContent=f.name;meta.textContent=mb(f);
 if(!/\.(mp4|mov|avi)$/i.test(f.name)||f.size>150*1024*1024){warning.textContent='Choose an MP4, MOV or AVI below 150 MB.';valid=false;}
 if(valid){url=URL.createObjectURL(f);player.src=url}
 submit.disabled=!valid;
}
player.addEventListener('loadedmetadata',()=>{const f=video.files[0]; if(!f)return;const duration=player.duration;
 if(Number.isFinite(duration)){meta.textContent=mb(f)+' · '+Math.floor(duration/60)+':'+String(Math.floor(duration%60)).padStart(2,'0');if(duration>300.1){warning.textContent='Video is longer than 5 minutes. Split the clip first.';valid=false;submit.disabled=true}}});
player.addEventListener('error',()=>{if(url&&valid)warning.textContent='Preview is unavailable in this browser. The AI worker may still be able to decode the clip.'});
function setGPS(){const f=gps.files[0];document.getElementById('gps-summary').textContent=f?f.name+' · '+mb(f):'No GPS file selected';}
function bindDrop(zone,input,update){
 for(const event of ['dragenter','dragover'])zone.addEventListener(event,e=>{e.preventDefault();zone.classList.add('drag-active')});
 for(const event of ['dragleave','drop'])zone.addEventListener(event,e=>{e.preventDefault();zone.classList.remove('drag-active')});
 zone.addEventListener('drop',e=>{if(e.dataTransfer.files.length){const dt=new DataTransfer();dt.items.add(e.dataTransfer.files[0]);input.files=dt.files;update();}})
}
video.addEventListener('change',setVideo);gps.addEventListener('change',setGPS);bindDrop(drop,video,setVideo);bindDrop(gpsDrop,gps,setGPS);
document.getElementById('clear-video').onclick=()=>{video.value='';setVideo()};
form.querySelector('input[name=name]').placeholder='e.g. Khopoli → Panaji via Kolhapur';
form.addEventListener('submit',e=>{
 if(!valid){e.preventDefault();return}
 if(!window.XMLHttpRequest||!window.FormData)return;
 e.preventDefault();errors.hidden=true;transfer.hidden=false;progress.value=0;percent.textContent='0%';label.textContent='Uploading footage…';submit.disabled=true;
 const xhr=new XMLHttpRequest();xhr.open('POST',form.action||location.href,true);
 xhr.upload.onprogress=e=>{if(e.lengthComputable){const n=Math.round(e.loaded/e.total*100);progress.value=n;percent.textContent=n+'%';if(n===100)label.textContent='Saving survey…'}};
 function fail(message){errors.textContent=message;errors.hidden=false;submit.disabled=false;label.textContent='Upload failed';errors.scrollIntoView({block:'center',behavior:'smooth'})}
 xhr.onerror=()=>fail('Connection interrupted. Check that the local web server is running and try again.');
 xhr.onload=()=>{if(xhr.status>=200&&xhr.status<300){let dest;
 try{dest=new URL(xhr.responseURL,location.href)}catch{dest=null}
 if(dest&&dest.origin===location.origin&&dest.pathname!==location.pathname){location.assign(dest.href);return}
 const doc=new DOMParser().parseFromString(xhr.responseText,'text/html');const serverErrors=doc.getElementById('upload-errors');fail(serverErrors?.textContent.trim()||'The upload was not accepted. Check your selected route and files.');
 }else fail('The server returned '+xhr.status+'. Check the terminal and try again.')};
 xhr.send(new FormData(form));
});
})();
