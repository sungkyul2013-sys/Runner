"""Queue of key frames: name, shot config, finish config."""
import json, sys
H={"day":[[0.70,0.64,0.58],14,170,0.85]}
Q=[
("k01",{"shot":"wake","npz":"@M/kneel.npz","frames":[196],"spp":44,"n":26000,"nap":60000},{"exposure":0.95,"bloom_t":0.8}),
("k02a",{"shot":"opens","npz":"@M/rise.npz","frames":[90],"spp":28,"n":60000,"nap":30000},{"exposure":0.25}),
("k02b",{"shot":"writing","npz":"@M/rise.npz","frames":[54],"spp":28,"n":46000,"nap":30000,"fine":0.6},{"exposure":0.1,"haze":[[0.72,0.75,0.78],40,420,0.7,0.3]}),
("k03",{"shot":"dot","npz":"@M/dotwalk.npz","frames":[130],"spp":20,"n":120000},{"exposure":0.55}),
("k04a",{"shot":"trench","npz":"@M/walk.npz","frames":[70],"spp":36,"n":60000,"nap":30000},{"exposure":0.35,"haze":[[0.55,0.56,0.60],10,140,0.7]}),
("k04b",{"shot":"greet","npz":"@M/salute.npz","stand":"@M/stand.npz","frames":[48],"spp":36,"n":50000,"nap":20000,"fuzz":400},{"exposure":0.0,"haze":H["day"]}),
("k05",{"shot":"voice","npz":"@M/rise.npz","frames":[62],"spp":24,"n":30000,"nap":15000},{"exposure":0.35,"haze":[[0.36,0.37,0.40],30,260,0.7,0.1]}),
("k07",{"shot":"clock","npz":"@M/rise.npz","frames":[92],"spp":24,"n":120000},{"exposure":0.0}),
("k08a",{"shot":"bead","npz":"@M/rise.npz","frames":[84],"spp":32,"n":46000,"nap":15000},{"exposure":0.6,"haze":[[0.20,0.22,0.27],20,200,0.6,0.1]}),
("k08b",{"shot":"veins","npz":"@M/run.npz","frames":[46],"spp":20,"n":60000},{"exposure":0.75}),
("k08c",{"shot":"toes","npz":"@M/rise.npz","skip":236,"frames":[70],"spp":32,"n":20000,"nap":30000},{"exposure":0.75}),
("k09a",{"shot":"tip","npz":"@M/rise.npz","frames":[284],"spp":32,"n":60000,"land":{"last":True},"sky":{"top":[0.022,0.028,0.042],"low":[0.30,0.33,0.38],"strength":0.75}},{"haze":[[0.20,0.22,0.26],12,120,0.95,0.5],"exposure":0.9}),
("k04c",{"shot":"four","npz":"@M/walk.npz","stand":"@M/stand.npz","frames":[40],"spp":28,"n":60000,"nap":15000},{"exposure":0.0,"haze":[[0.70,0.64,0.58],40,520,0.75,0.6]}),
("k06a",{"shot":"quake","npz":"@M/fall.npz","frames":[66],"spp":24,"n":40000,"burst":"@K/b2.npz","far_bursts":2,"back":6.0,"side":2.2},{"exposure":0.2,"haze":[[0.45,0.38,0.31],15,140,0.5,0.2]}),
("k06b",{"shot":"quake","npz":"@M/fall.npz","frames":[112],"spp":32,"n":30000,"burst":"@K/b2.npz","far_bursts":1,"back":5.4,"side":2.0},{"exposure":1.0,"haze":[[0.20,0.15,0.11],15,140,0.4,0.2]}),
("k09s",{"shot":"seep","npz":"@M/rise.npz","frames":[72],"spp":32,"n":30000,"nap":30000},{"exposure":0.6,"haze":[[0.22,0.25,0.30],10,120,0.7,0.3]}),
("k09b",{"shot":"drag","npz":"@M/kneel.npz","frames":[64],"spp":32,"n":46000,"nap":15000,"land":{"last":True}},{"exposure":0.8,"haze":[[0.20,0.22,0.26],14,150,0.85,0.3]}),
("k09c",{"shot":"comma","npz":"@M/kneel.npz","frames":[70],"spp":20,"n":120000,"land":{"last":True}},{"exposure":0.55}),
("k10",{"shot":"fold","npz":"@M/rise.npz","frames":[80],"spp":24,"n":50000,"nap":15000},{"exposure":0.6,"haze":[[0.16,0.18,0.22],30,400,0.6,0.2]}),
]
if __name__=='__main__':
    for n,a,b in Q:
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        a.setdefault('w',1200); print(n+'\t'+json.dumps(a)+'\t'+json.dumps(b))
