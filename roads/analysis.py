"""CPU inference for the pinned SafeVixAI YOLOv8n ONNX artifact."""
import csv, io, math, os, bisect, hashlib, shutil, subprocess
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort

MODEL = Path(__file__).resolve().parents[1]/"models"/"road_damage.onnx"
LABELS = ["Pothole","Crack","Manhole"]

def parse_track(file):
    if not file: return []
    if file.size > 5_000_000: raise ValueError("GPS file exceeds 5 MB.")
    rows = []
    for row in csv.DictReader(io.StringIO(file.read().decode("utf-8-sig"))):
        t,y,x = [float(row[k]) for k in ("seconds","lat","lng")]
        if not (math.isfinite(t) and 0<=t<=301 and -90<=y<=90 and -180<=x<=180):
            raise ValueError("Invalid GPS coordinates or time.")
        if rows and t<=rows[-1][0]: raise ValueError("GPS times must increase.")
        rows.append([t,y,x])
        if len(rows)>10000: raise ValueError("GPS file has too many records; downsample to 1–10 Hz.")
    if not rows: raise ValueError("No GPS records found.")
    return rows

def position(track,t):
    if not track: return None,None
    i = bisect.bisect_left(track,[t,-91,-181])
    candidates=track[max(0,i-1):i+1]
    stamp,y,x=min(candidates,key=lambda p:abs(p[0]-t))
    return (y,x) if abs(stamp-t)<=2 else (None,None)

class Detector:
    def __init__(self,path=MODEL):
        path=Path(path)
        self.version="onnx:"+hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=2
        opt.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(path),sess_options=opt,providers=["CPUExecutionProvider"])
        self.input=self.session.get_inputs()[0].name

    def detect(self,frame,threshold=.35):
        h,w=frame.shape[:2]
        scale=min(640/w,640/h)
        nw,nh=round(w*scale),round(h*scale)
        dx,dy=(640-nw)//2,(640-nh)//2
        img=np.full((640,640,3),114,np.uint8)
        img[dy:dy+nh,dx:dx+nw]=cv2.resize(frame,(nw,nh))
        data=cv2.cvtColor(img,cv2.COLOR_BGR2RGB).transpose(2,0,1)[None].astype(np.float32)/255
        output=self.session.run(None,{self.input:data})[0]
        if output.shape!=(1,7,8400):
            raise ValueError("Unexpected model output. Expected SafeVixAI 3-class YOLOv8.")
        rows=output[0].T
        results=[]
        for cls,label in enumerate(LABELS):
            scores=rows[:,4+cls]
            ids=np.flatnonzero(scores>=threshold)
            if not len(ids): continue
            boxes=[]
            for i in ids:
                cx,cy,bw,bh=rows[i,:4]
                l,t=(cx-bw/2-dx)/scale,(cy-bh/2-dy)/scale
                r,b=(cx+bw/2-dx)/scale,(cy+bh/2-dy)/scale
                l,t,r,b=np.clip([l,t,r,b],[0,0,0,0],[w,h,w,h]).astype(int)
                boxes.append([int(l),int(t),int(r-l),int(b-t)])
            indices=cv2.dnn.NMSBoxes(boxes,scores[ids].tolist(),threshold,.45)
            for j in np.asarray(indices).flatten()[:30]:
                x,y,bw,bh=boxes[j]
                if bw<1 or bh<1: continue
                results.append(dict(label=label,confidence=round(float(scores[ids[j]]),4),bbox=[x,y,bw,bh]))
        return sorted(results,key=lambda r:-r["confidence"])[:30]

def read_signs(frame):
    """Optional neural OCR on blue/green sign-like rectangles. Not a sign classifier."""
    binary=os.getenv("TESSERACT_CMD") or shutil.which("tesseract")
    if not binary or os.getenv("ROAD_OCR","1")=="0": return []
    h,w=frame.shape[:2]
    hsv=cv2.cvtColor(frame,cv2.COLOR_BGR2HSV)
    mask=cv2.bitwise_or(cv2.inRange(hsv,(85,85,40),(135,255,255)),cv2.inRange(hsv,(35,80,45),(85,255,255)))
    mask[h*3//4:]=0
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
    candidates=[]
    for c in cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,bw,bh=cv2.boundingRect(c)
        if bw>=65 and bh>=24 and 1.1<bw/bh<7 and bw*bh<.25*w*h and cv2.contourArea(c)>.65*bw*bh:
            candidates.append((x,y,bw,bh))
    out=[]
    for x,y,bw,bh in sorted(candidates,key=lambda b:-b[2]*b[3])[:2]:
        crop=frame[y:y+bh,x:x+bw]
        if bw<300: crop=cv2.resize(crop,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
        ok,buf=cv2.imencode(".png",crop)
        if not ok: continue
        try:
            res=subprocess.run([binary,"stdin","stdout","-l",os.getenv("OCR_LANG","eng"),"--oem","1","--psm","6"],
                input=buf.tobytes(),capture_output=True,timeout=5,check=True)
            text=" ".join(res.stdout.decode("utf-8",errors="replace").split())[:150]
            if text: out.append(dict(text=text,bbox=[x,y,bw,bh]))
        except (OSError,subprocess.SubprocessError):
            continue
    return out

def inspect_frame(frame,detector):
    detections=detector.detect(frame)
    gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    defects=[d for d in detections if d["label"] in ("Pothole","Crack")]
    if defects:
        d=defects[0]; kind=d["label"]; confidence=d["confidence"]; reason="Neural network candidate"
    elif gray.mean()<50 or gray.std()<24:
        kind="Poor visibility"; confidence=None; reason="Brightness / contrast screening"
    elif detections:
        d=detections[0]; kind=d["label"]; confidence=d["confidence"]; reason="Neural network candidate; manhole may be normal"
    else:
        kind="Clear"; confidence=None; reason="No flag; manual review required"
    sign_text=read_signs(frame)
    annotated=frame.copy()
    for sign in sign_text:
        x,y,w,h=sign["bbox"]
        cv2.rectangle(annotated,(x,y),(x+w,y+h),(240,180,35),2)
    for d in detections:
        x,y,w,h=d["bbox"]
        cv2.rectangle(annotated,(x,y),(x+w,y+h),(0,215,245),2)
        cv2.putText(annotated,f'{d["label"]} {d["confidence"]:.0%}',(x,max(18,y-5)),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,215,245),2)
    ok,jpg=cv2.imencode(".jpg",annotated,[cv2.IMWRITE_JPEG_QUALITY,85])
    if not ok: raise ValueError("Could not encode frame.")
    return dict(kind=kind,confidence=confidence,reason=reason,detections=detections,sign_text=sign_text,jpeg=jpg.tobytes())

def scan(path,detector,on_progress=lambda p:None):
    cap=cv2.VideoCapture(str(path))
    try:
        fps=cap.get(cv2.CAP_PROP_FPS)
        frames=cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not cap.isOpened() or not 0<fps<=240 or not math.isfinite(frames) or frames<=0:
            raise ValueError("Cannot decode this clip. Use a constant-frame-rate MP4.")
        duration=frames/fps
        if duration>300.1: raise ValueError("Clip longer than 5 minutes. Split before upload.")
        results=[]
        for t in range(0,math.ceil(duration),2):
            if t and not cap.set(cv2.CAP_PROP_POS_FRAMES,round(t*fps)): break
            ok,frame=cap.read()
            if not ok: break
            h,w=frame.shape[:2]
            if w>960: frame=cv2.resize(frame,(960,round(h*960/w)))
            results.append(dict(second=t,**inspect_frame(frame,detector)))
            on_progress(min(95,round(95*(t+2)/duration)))
        if not results: raise ValueError("No readable frames.")
        return duration,results
    finally: cap.release()
