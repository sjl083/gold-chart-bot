import os,base64,time,threading,requests
from flask import Flask
TG=os.environ["TELEGRAM_TOKEN"]; GK=os.environ["GROQ_API_KEY"]
API=f"https://api.telegram.org/bot{TG}"
app=Flask(__name__)
@app.route("/")
def home(): return "Gold Chart Bot running"
def send(cid,txt): requests.post(API+"/sendMessage",json={"chat_id":cid,"text":txt},timeout=30)
def analyze(img):
 b64=base64.b64encode(img).decode()
 prompt="""Analyze this trading chart screenshot. Read symbol, timeframe and current price from image if visible. Decide BUY, SELL or WAIT. Reply ONLY in this format:
SIGNAL: BUY/SELL/WAIT
PAIR: 
TIMEFRAME: 
ENTRY: 
SL: 
TP1: 
TP2: 
CONFIDENCE: /10
REASON: 2 short lines about trend, support/resistance and candle confirmation.
If price levels are not readable, say WAIT and ask for clearer chart with price scale visible. Make SL/TP realistic from visible swing high/low, risk reward at least 1:1.5. Never guarantee profit."""
 data={"model":"meta-llama/llama-4-scout-17b-16e-instruct","messages":[{"role":"user","content":[{"type":"text","text":prompt},{"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+b64}}]}],"temperature":0.2,"max_completion_tokens":500}
 r=requests.post("https://api.groq.com/openai/v1/chat/completions",headers={"Authorization":"Bearer "+GK},json=data,timeout=60)
 r.raise_for_status(); return r.json()["choices"][0]["message"]["content"]
def bot():
 off=0
 while True:
  try:
   ups=requests.get(API+"/getUpdates",params={"offset":off,"timeout":30},timeout=40).json().get("result",[])
   for u in ups:
    off=u["update_id"]+1; m=u.get("message",{}); cid=m.get("chat",{}).get("id")
    if not cid: continue
    if "photo" in m:
     send(cid,"Analyzing chart...")
     fid=m["photo"][-1]["file_id"]
     path=requests.get(API+"/getFile",params={"file_id":fid},timeout=30).json()["result"]["file_path"]
     img=requests.get(f"https://api.telegram.org/file/bot{TG}/{path}",timeout=30).content
     try: send(cid,analyze(img))
     except Exception as e: send(cid,"Error analyzing: "+str(e)[:300])
    else: send(cid,"Send me a clear chart screenshot with price visible. I will reply BUY/SELL/WAIT with Entry, SL and TP.")
  except Exception: time.sleep(3)
threading.Thread(target=bot,daemon=True).start()
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))
