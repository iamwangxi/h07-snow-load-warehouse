"""Independent check of the three H07 control traces, using exact decimal comparisons."""
from decimal import Decimal
import json
from pathlib import Path
import sys

def check(path):
    for case in ('main','light','braced'):
        record=json.loads((path/(case+'.json')).read_text(),parse_float=Decimal)
        z=record['z']
        if len(z)!=96 or any(len(f)!=3 or any(len(layer)!=5 for layer in f) for f in z):
            raise ValueError('Expected 96 frames x 3 groups x 5 segments')
        firsts=[[next((i+1 for i,item in enumerate(z)
                       if z[0][layer][j]-item[layer][j]>Decimal('0.12')),None)
                       for j in range(5)] for layer in range(2)]
        if firsts!=record['first']:
            raise ValueError((case,firsts,record['first']))
        if case=='main':
            if not all(a and b and a<b for a,b in zip(firsts[0][:4],firsts[1][:4])) or any(layer[4] for layer in firsts):
                raise ValueError('Check first contact and control bay')
        elif any(any(x) for x in firsts):
            raise ValueError('Unexpected motion in '+case)
        print('PASS',case,'roof',firsts[0],'loft',firsts[1])
if __name__=='__main__':
    check(Path(sys.argv[1]))
