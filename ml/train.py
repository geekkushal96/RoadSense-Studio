"""Optional retraining: expects licensed, locally prepared YOLO data and base weights.
The default bundled runtime uses ONNX only; install ML dependencies separately.
"""
import argparse
from pathlib import Path
from ultralytics import YOLO

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data",required=True,help="Dataset YAML containing disjoint train/val/test splits")
    p.add_argument("--base",required=True,help="Trusted local .pt weights with suitable license")
    p.add_argument("--epochs",type=int,default=50)
    p.add_argument("--device",default="cpu")
    a=p.parse_args()
    base=Path(a.base).resolve()
    if not base.is_file(): raise SystemExit("Supply trusted local weights.")
    m=YOLO(str(base))
    result=m.train(data=str(Path(a.data).resolve()),epochs=a.epochs,imgsz=640,device=a.device,project="runs",name="road-damage")
    best=YOLO(str(Path(result.save_dir)/"weights"/"best.pt"))
    metrics=best.val(data=str(Path(a.data).resolve()),split="test",imgsz=640,device=a.device)
    print(metrics.results_dict)
    path=best.export(format="onnx",imgsz=640,opset=12,dynamic=False,nms=False)
    print("Candidate model exported:",path,"; compare holdout metrics before deployment.")
if __name__=="__main__":main()
