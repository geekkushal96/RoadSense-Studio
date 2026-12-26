"""Run the supplied ONNX detector on one local image."""
import argparse,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cv2
from roads.analysis import Detector,inspect_frame
p=argparse.ArgumentParser()
p.add_argument("image")
p.add_argument("--output",default="annotated.jpg")
args=p.parse_args()
frame=cv2.imread(args.image)
if frame is None: raise SystemExit("Image unreadable")
h,w=frame.shape[:2]
if w>960:frame=cv2.resize(frame,(960,round(h*960/w)))
r=inspect_frame(frame,Detector())
Path(args.output).write_bytes(r.pop("jpeg"))
print(json.dumps(r,indent=2))
