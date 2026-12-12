import sys; from PIL import Image, ImageDraw
d=sys.argv[1]; n=sys.argv[2:] or ["idle","back2","back4","strafe3","lookup","lookdown","nod","tilt","walkback","walk","sit","crouch"]
W=Image.new("RGB",(6*400,(len(n)*2+5)//6*400)); D=ImageDraw.Draw(W)
for k,a in enumerate([x+s for x in n for s in("","_b")]): p=(k%6*400,k//6*400); W.paste(Image.open(f"{d}/{a}.png").resize((400,400)),p); D.text((p[0]+6,p[1]+6),a,(200,0,0))
W.save(d+"/sheet.png")
