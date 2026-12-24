"""Do the arms pass through the other man on their way from open arms to the embrace? path3.py pose.npz"""
import sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src'); import body, uniform
Q = json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[1]); two = object.__new__(uniform.Two); two.p = p; two.J = {'south': 0, 'north': 0}; seq = two.moves(H); B = two.bodies(seq); print(len(B)); two.path(B, step=2)
