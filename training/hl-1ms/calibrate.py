"""Calibrate exclusively by time on excluded seeds, before drawing the survey."""
from budget import *
from math import log
if __name__=='__main__':
    if Path('freeze.json').exists():raise RuntimeError('Frozen. Use survey.py for resumption.')
    a=pilot(.60,12,133500094,'probe-0')
    b=pilot(.72,12,133500094,'probe-1')
    slope=log(b/a)/.12
    level=round(.60+log(923/a)/slope,3)
    for j in range(5):
        us=pilot(level,48,133500095+j,'calibrate-'+str(j))
        if us<=956 and (us>=862 or j>=2):
            store('selection.json',dict(**setting(level),pilotUs=us,check=j))
            print('selected',level,us)
            break
        level=round(level+max(-.10,min(.07,log(917/us)/slope)),3)
    else:raise RuntimeError('Outside calibration range')
