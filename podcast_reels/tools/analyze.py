import cv2, numpy as np, subprocess, json, sys
W,H=480,270; FPS=5
fc=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
pc=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_profileface.xml")
res={}
for rid,s,e in json.load(open("ranges.json")):
    p=subprocess.Popen(["ffmpeg","-v","error","-ss",str(s),"-i","../src/podcast.mp4","-t",str(e-s),"-vf",f"fps={FPS},scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
    i=0
    while True:
        b=p.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        f=np.frombuffer(b,np.uint8).reshape(H,W,3)
        g=cv2.equalizeHist(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY))
        faces=[[int(v) for v in x] for x in fc.detectMultiScale(g,1.1,5,minSize=(14,14))]
        prof=[[int(v) for v in x] for x in pc.detectMultiScale(g,1.1,5,minSize=(14,14))]
        prof+=[[int(W-x-w),int(y),int(w),int(h)] for x,y,w,h in pc.detectMultiScale(cv2.flip(g,1),1.1,5,minSize=(14,14))]
        hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV)
        m=cv2.inRange(hsv,(92,45,110),(112,170,255))
        a=int(m.sum()/255); cx=float(np.nonzero(m)[1].mean()/W) if a>50 else -1
        small=cv2.resize(g,(32,18)).flatten().tolist()
        res[f"{round(s+i/FPS,1)}"]=dict(f=faces,p=prof,ba=a,bx=cx,th=small)
        i+=1
    print(rid,flush=True)
json.dump(res,open("frames.json","w"))
