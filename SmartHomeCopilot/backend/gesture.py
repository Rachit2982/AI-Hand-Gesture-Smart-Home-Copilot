from math import acos, degrees, sqrt

def angle(a,b,c):
    u=[a[i]-b[i] for i in range(3)]; v=[c[i]-b[i] for i in range(3)]
    n=sqrt(sum(x*x for x in u)*sum(x*x for x in v))
    return degrees(acos(max(-1,min(1,sum(x*y for x,y in zip(u,v))/n)))) if n else 0

def classify(p):
    # Pixel-scaled coordinates; joint angles are largely rotation independent.
    fingers=tuple(angle(p[m],p[j],p[t])>155 and angle(p[j],p[k],p[t])>150 for m,j,k,t in [(5,6,7,8),(9,10,11,12),(13,14,15,16),(17,18,19,20)])
    thumb=angle(p[1],p[2],p[4])>145 and angle(p[2],p[3],p[4])>150
    if thumb and not any(fingers):
        dx=p[4][0]-p[2][0]; dy=p[4][1]-p[2][1]
        if abs(dy)>abs(dx)*1.2: return 'THUMBS_UP' if dy<0 else 'THUMBS_DOWN'
        return 'UNKNOWN'
    return {(False,(True,True,False,False)):'TWO_FINGERS',(False,(True,False,False,False)):'ONE_FINGER',(False,(True,True,True,False)):'THREE_FINGERS',(False,(True,True,True,True)):'FOUR_FINGERS',(True,(True,True,True,True)):'OPEN_PALM',(False,(False,False,False,False)):'FIST'}.get((thumb,fingers),'UNKNOWN')

MAPPING={'THUMBS_UP':('light','on'),'THUMBS_DOWN':('light','off'),'TWO_FINGERS':('fan','on'),'ONE_FINGER':('fan','off'),'THREE_FINGERS':('ac','on'),'FOUR_FINGERS':('ac','off'),'OPEN_PALM':('door','open'),'FIST':('door','close')}

class Gate:
    def __init__(self, hold=.7): self.hold=hold; self.candidate=None; self.since=0; self.sent=None
    def update(self,g,now):
        if g!=self.candidate: self.candidate=g; self.since=now
        if now-self.since<self.hold: return None
        if g not in MAPPING: self.sent=None; return None
        if g==self.sent: return None
        self.sent=g; return MAPPING[g]
