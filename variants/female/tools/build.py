#!/usr/bin/env python3
"""Rebuild the unverified female display variant of Acu361.

  MH=/path/to/makehuman python3 variants/female/tools/build.py

MH is a checkout of github.com/makehumancommunity/makehuman (the base mesh, targets and default rig are CC0).
Needs numpy, scipy, trimesh, rtree (and blender-asset-tracer with ACUSIM=/path/to/acuSim for the head/neck check). Writes variants/female/{garment.glb,data/*}; and runs
prepare.mjs --variant female and the automatic check (which also moves drifted points back along their ruler).
"""
import os, sys, subprocess
from paths import W, MH, HERE
if not MH and '--check-only' not in sys.argv: sys.exit('set MH to a makehuman checkout')
steps=['s8_check.py'] if '--check-only' in sys.argv else ['s1_makehuman.py','s2_joints.py','s3_labels.py','s4_pose.py','s5_fit.py','s6_carry.py']
SITE=os.path.join(HERE,'..','..','..','site')
prep=lambda: subprocess.run(['node','scripts/prepare.mjs','--variant','female'],cwd=SITE,check=True)
for s in steps:
    print('==',s,flush=True)
    subprocess.run([sys.executable,os.path.join(HERE,s)],cwd=W,check=True)
if '--check-only' not in sys.argv:
    prep()                                                    # lift.json is needed by the check
    print('== s8_check.py --fix',flush=True)
    subprocess.run([sys.executable,os.path.join(HERE,'s8_check.py'),'--fix'],cwd=W,check=True)
    prep()
if os.environ.get('ACUSIM'):
    print('== s9_acusim.py',flush=True)
    subprocess.run([sys.executable,os.path.join(HERE,'s9_acusim.py')],cwd=W,check=True)
    prep()
