import os, time, threading
from pathlib import Path
from collections import deque
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv
import requests
from gesture import classify, Gate, MAPPING
load_dotenv(Path(__file__).with_name('.env'))
MOCK=os.getenv('MOCK_MODE','true').lower()=='true'
ESP=os.getenv('ESP32_URL','http://192.168.1.105').rstrip('/')
state={'light':False,'fan':False,'door':False,'ac':False}
logs=deque(maxlen=30); lock=threading.RLock()

def command(device,action,source='manual'):
    if device not in state or action not in (('open','close') if device=='door' else ('on','off')): raise ValueError('Invalid device/action')
    with lock:
        try:
            if MOCK: state[device]=action in ('on','open')
            else:
                r=requests.post(f'{ESP}/{device}/{action}',timeout=3); r.raise_for_status(); state.update({k:bool(r.json()[k]) for k in state})
            logs.appendleft({'time':time.strftime('%H:%M:%S'),'message':f'{source}: {device} {action}','ok':True})
            return dict(state)
        except (requests.RequestException, ValueError, KeyError) as e:
            logs.appendleft({'time':time.strftime('%H:%M:%S'),'message':f'{device}: command failed','ok':False}); raise RuntimeError('ESP32 command failed') from e

class Camera:
    def __init__(self):
        self.lock=threading.Lock(); self.stop_event=threading.Event(); self.thread=None; self.frame=None; self.gesture='NONE'; self.error=None
    def start(self):
        with self.lock:
            if self.thread and self.thread.is_alive(): return
            self.stop_event.clear(); self.error=None; self.frame=None; self.gesture='NONE'; self.thread=threading.Thread(target=self.run,daemon=True); self.thread.start()
    def stop(self):
        self.stop_event.set()
        if self.thread: self.thread.join(timeout=5)
    def run(self):
        cap=None
        try:
            import cv2, mediapipe as mp
            cap = cv2.VideoCapture(
                int(os.getenv('CAMERA_INDEX', '0')),
                cv2.CAP_DSHOW
            )
            if not cap.isOpened(): raise RuntimeError('Cannot open laptop camera')
            gate=Gate(); hands=mp.solutions.hands
            with hands.Hands(max_num_hands=1,min_detection_confidence=.7,min_tracking_confidence=.7) as detector:
                while not self.stop_event.is_set():
                    ok,frame=cap.read()
                    if not ok: raise RuntimeError('Camera frame unavailable')
                    frame=cv2.flip(frame,1); h,w=frame.shape[:2]; result=detector.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)); g='NONE'
                    if result.multi_hand_landmarks:
                        hand=result.multi_hand_landmarks[0]; g=classify([(p.x*w,p.y*h,p.z*w) for p in hand.landmark]); mp.solutions.drawing_utils.draw_landmarks(frame,hand,hands.HAND_CONNECTIONS)
                    self.gesture=g; cmd=gate.update(g,time.monotonic())
                    if cmd:
                        try: command(*cmd,source=g)
                        except RuntimeError: pass
                    cv2.putText(frame,g,(15,35),cv2.FONT_HERSHEY_SIMPLEX,.8,(0,255,0),2)
                    ok,buf=cv2.imencode('.jpg',frame)
                    if ok: self.frame=buf.tobytes()
        except Exception as e: self.error=str(e)
        finally:
            if cap is not None: cap.release()
            self.frame=None
    def info(self): return {'running':bool(self.thread and self.thread.is_alive() and not self.stop_event.is_set()),'gesture':self.gesture,'error':self.error}
cam=Camera()
@asynccontextmanager
async def lifespan(app):
    yield
    cam.stop()
app=FastAPI(title='Smart Home Copilot',lifespan=lifespan)
class Command(BaseModel):
    device:str
    action:str
@app.post('/api/command')
def control(c:Command):
    try: return {'devices':command(c.device,c.action)}
    except ValueError as e: raise HTTPException(400,str(e))
    except RuntimeError as e: raise HTTPException(503,str(e))
@app.get('/api/status')
def status():
    online=True; sensors={'temperature':None,'humidity':None}
    with lock:
        if MOCK: sensors={'temperature':24.5,'humidity':58.0}
        else:
            try:
                r=requests.get(ESP+'/status',timeout=2); r.raise_for_status(); data=r.json(); state.update({k:bool(data[k]) for k in state}); sensors={k:data.get(k) for k in sensors}
            except (requests.RequestException,ValueError,KeyError): online=False
        return {'mock':MOCK,'online':online,'devices':dict(state),'sensors':sensors,'logs':list(logs),'camera':cam.info()}
@app.post('/api/camera/start')
def start(): cam.start(); return cam.info()
@app.post('/api/camera/stop')
def stop(): cam.stop(); return cam.info()
@app.get('/api/camera/feed')
def feed():
    def frames():
        while cam.info()['running']:
            if cam.frame: yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n'+cam.frame+b'\r\n'
            time.sleep(.05)
    return StreamingResponse(frames(),media_type='multipart/x-mixed-replace; boundary=frame')
DIST=Path(__file__).resolve().parents[1]/'frontend'/'dist'
if DIST.exists():
    app.mount('/assets',StaticFiles(directory=DIST/'assets'),name='assets')
    @app.get('/')
    def home(): return FileResponse(DIST/'index.html')
