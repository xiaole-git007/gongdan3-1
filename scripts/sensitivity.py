"""Fit a second D02 screening point from normal validation images only."""
from src.anomaly.model import *
from src.prepare import dump
@torch.inference_mode()
def main():
    bank,old,_=load(True)
    val=[r for r in cases("D02") if r["split"]=="val"]
    assert all(not r["ground_truth"]["y"] for r in val)
    scores=[]
    for i in range(0,len(val),4):
        heat=heatmaps([cv2.imread(r["input_path"]) for r in val[i:i+4]],bank,True)
        scores.extend(heat.max((1,2)).tolist())
    threshold=float(np.quantile(scores,.80))
    dump(Path("configs/anomaly/screen.json"),dict(threshold=threshold,normal_quantile=.80,validation=len(scores)))
    rows=json.loads(Path("outputs/D021/pred.json").read_text("utf8"))
    def counts(t):
        y=np.array([r["ground_truth"]["y"] for r in rows])
        z=np.array([r["score"]>=t for r in rows])
        return dict(threshold=t,tp=int(sum(z & (y==1))),fp=int(sum(z & (y==0))),fn=int(sum(~z & (y==1))),tn=int(sum(~z & (y==0))))
    result=dict(base=counts(old),screen=counts(threshold))
    dump(Path("docs/screen.json"),result)
    print(result)
if __name__=="__main__":main()
