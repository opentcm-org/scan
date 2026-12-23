# Paths for the female-variant build. Run from this folder:  MH=/path/to/makehuman-checkout python3 build.py
import os
HERE=os.path.dirname(os.path.abspath(__file__))
REPO=os.path.abspath(os.path.join(HERE,'..','..','..'))+'/'          # repository root
OUT=os.path.join(REPO,'variants','female')+'/'
MH=os.environ.get('MH','')                                            # github.com/makehumancommunity/makehuman checkout
W=os.environ.get('WORK',os.path.join(HERE,'_work'))+'/'
os.makedirs(W,exist_ok=True)
