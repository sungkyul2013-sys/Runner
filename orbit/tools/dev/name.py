"""copies every take to nm/<label>.mp3 by words of its prompt"""
import json,shutil,os
m=json.load(open('takes.json')); K=[('afterburner','ab'),('full dry thrust','jet_mil'),('idling on the ground, high','jet_idle'),('at cruise power','prop'),('engine idling slowly','prop_idle'),('cannon','gun'),('bomb blast','boom1'),('turbofan','fan'),('cockpit in steady','cabin'),('rushing past','wind'),('Sonic boom','sonic'),('passing very low','flyby'),('landing gear moving','gear_move'),('locking into','gear_lock'),('screeching','squeal'),('launch rail','missile')]
LAB=json.load(open('labels.json')) if os.path.exists('labels.json') else {}
new=[]
for g,q in m.items():
    n=LAB.get(g) or next((b for a,b in K if a in (q['prompt'] or '')),None)
    if not n: new.append((g,q['dur'],q['prompt'])); continue
    if not os.path.exists(f'nm/{n}.mp3'): print('+',n)
    shutil.copy(f'raw/{g}.mp3',f'nm/{n}.mp3')
for x in new: print('?',*x)
