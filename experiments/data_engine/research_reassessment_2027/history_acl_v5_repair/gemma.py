"""Single-image offline Gemma inference, isolated from the v5 training controller."""
import argparse, hashlib, json, os, time, sys
from pathlib import Path
if not __debug__ or os.environ.get("CUDA_VISIBLE_DEVICES") != "":
    raise RuntimeError("Use bash gemma.sh without -O")
from PIL import Image
import torch
from transformers import Gemma3ForConditionalGeneration, AutoProcessor
from peft import PeftModel
from common4 import SYSTEM, render, dev, ROOT, T
from score4 import score

BASE = Path(__file__).resolve().parent.parent/"history_acl_v5"
P = BASE/"private"
WEIGHTS = P/"net/gemma"
ADAPTER = P/"gdev502-1/acl5_gdev502_1_0/850"


def log(*args):
    print(time.strftime("%FT%TZ",time.gmtime()), *args, file=sys.stderr, flush=True)


def verify(path, expected):
    with path.open("rb") as fp:
        if hashlib.file_digest(fp,"sha256").hexdigest()!=expected:
            raise ValueError("Checksum mismatch "+path.name)


def load():
    log("Checking pinned Gemma base and step 850 adapter")
    for path, manifest in [(WEIGHTS, json.loads((BASE/"base_g.json").read_text())["files"]),
                           (ADAPTER, json.loads((ADAPTER/"manifest.json").read_text()))]:
        for key, value in manifest.items():
            if key.endswith((".safetensors",".json",".model")):
                verify(path/key, value)
    cfg = json.loads((ADAPTER/"adapter_config.json").read_text())
    assert len(cfg["target_modules"]) == 68 and Path(cfg["base_model_name_or_path"]) == WEIGHTS
    processor = AutoProcessor.from_pretrained(WEIGHTS, local_files_only=True)
    assert processor.tokenizer.is_fast
    model = Gemma3ForConditionalGeneration.from_pretrained(WEIGHTS, local_files_only=True,
            torch_dtype=torch.float32, attn_implementation="sdpa",low_cpu_mem_usage=True)
    model = PeftModel.from_pretrained(model,ADAPTER,local_files_only=True,is_trainable=False).eval()
    assert sum("lora_B." in k for k,v in model.named_parameters()) == 68
    assert all(v.device.type=="cpu" for v in model.parameters())
    log("Loaded 68 adapter modules on CPU")
    return model,processor


def prepare(proc, image, case, cell):
    messages=[dict(role="system",content=SYSTEM),dict(role="user",content=[
        dict(type="image"), dict(type="text",text=render(case,cell))])]
    text=proc.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
    inputs=proc(images=[image],text=[text],return_tensors="pt",add_special_tokens=False)
    ids=inputs.input_ids
    assert ids.shape[1]+96<=2048 and ids[0,0].item()==2
    assert int((ids==262144).sum())==256 and torch.equal(inputs.token_type_ids,(ids==262144).long())
    return inputs


@torch.inference_mode()
def predict(model,proc,inputs,cell):
    n=inputs.input_ids.shape[1]
    tokens=model.generate(**inputs,max_new_tokens=96,do_sample=False,use_cache=True,
                          eos_token_id=[1,106],pad_token_id=0,logits_to_keep=1)[0,n:].tolist()
    if not tokens or tokens[-1] not in (1,106):
        raise ValueError("Missing EOS")
    raw=proc.tokenizer.decode(tokens[:-1],skip_special_tokens=False)
    if score(raw,cell[2],{"action":"back"})["I"]:
        raise ValueError("Rejected invalid prediction")
    return json.loads(raw)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--controls",type=Path,help="UI tree request. No v5 evaluation")
    parser.add_argument("--check-controls",action="store_true")
    parser.add_argument("--request",type=Path,help='JSON with image, goal, optional history and cell')
    parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args()
    if sum(map(bool,(args.smoke,args.request,args.controls,args.check_controls)))!=1:
        parser.error("Select exactly one mode")
    if args.controls or args.check_controls:
        from controls import choose,candidates
        if args.controls:
            case=json.loads(args.controls.read_text())
            size=Image.open(args.controls.parent/case["image"]).size
            choices=candidates((args.controls.parent/case["xml"]).read_bytes(),size)
            assert case.get("key","action") in ("action","kind")
            model,proc=load()
            print(json.dumps(choose(model,proc,case["goal"],choices,size,case.get("key","action"))))
            return
        size=(1080,2400)
        choices=candidates((P/"com.arduia.expense.xml").read_bytes(),size)
        model,proc=load()
        ok=0
        for goal,label in (("Select United States English","United States(English)"),
                           ("Select Chinese","China (Chinese)"),("Go to the next screen","NEXT"),
                           ("Select Myanmar language","Myanmar(Burma)"),("Search for a language","Search")):
            r=choose(model,proc,goal,choices,size,"action")
            x,y,b,c=next(u["bounds"] for u in choices if u["label"]==label)
            hit="x" in r and x<=round(r["x"]*1079)<b and y<=round(r["y"]*2399)<c
            ok+=hit
            log("fixture",label,"hit",hit)
        log("UI selection smoke",ok,"/ 5, one archived screen")
        return
    if args.smoke == bool(args.request):
        parser.error("Choose --request or --smoke")
    if args.smoke:
        import numpy as np
        case=dev()[0][1]
        image=Image.open(ROOT/case["path"]).convert("RGB")
        rows=json.loads((P/"g/gate").read_bytes())
        cells=["D-ab","Hkkb"]
    else:
        case=json.loads(args.request.read_text())
        image=Image.open(args.request.parent/case["image"]).convert("RGB")
        case.setdefault("history",[])
        if not isinstance(case["goal"],str) or not case["goal"].strip() or \
           len(case["history"])>3 or not all(T.valid(x) for x in case["history"]):
            raise ValueError("Expected a goal and up to 3 complete action records")
        cells=[case.get("cell","Haab")]
    model,proc=load()
    for cell in cells:
        if cell not in ["D-ab","D-kb"]+[z+h+o+"b" for z in "HT" for h in "ak" for o in "ak"]:
            raise ValueError("Unsupported cell")
        inputs=prepare(proc,image,case,cell)
        if args.smoke:
            row,=[r for r in rows if r["i"]==0 and r["cell"]==cell]
            assert row["ids"]==inputs.input_ids[0].tolist()
            assert np.array_equal(inputs.pixel_values.numpy(),np.load(P/"g/dev/0.npy"))
            log(cell,"IDs, pixel tensor and visual mask checked")
        result=predict(model,proc,inputs,cell)
        if args.smoke:
            log(cell,"valid greedy output",list(result), "type",result.get("action",result.get("kind")))
        else:
            print(json.dumps(result,ensure_ascii=False))
    log("PASS inference only, no execution or eligibility change")


if __name__=="__main__":
    main()
