"""Only the isolated AppContainer process runs the submitted tests and source files."""
import json
import sys
import study

def grade(packet, op):
    case = study.DOMAINS[packet['mission']]
    original = next(k for k,v in study.v3plan.DOMAINS.items() if v==case)
    result = study.grade.grade(dict(packet,mission=original),op)
    if op=='regression':
        result['mission']=packet['mission']
    return result

if __name__=='__main__':
    print(json.dumps(grade(json.load(sys.stdin.buffer),sys.argv[1]),allow_nan=False))
