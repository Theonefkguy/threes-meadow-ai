"""Screen search in the triple phase only. The holdout of new regular seeds is still untouched."""
from confirm import best,metrics,read,run
from pathlib import Path
def screen():
    n=best()
    for m in (0,1,2):
        run('budget',n,m,'reserve',320)
if __name__=='__main__':screen()
