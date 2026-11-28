import sys
p=sys.argv[1]; s=open(p,encoding="utf-8").read()
B=chr(92)
s="".join(ch if ord(ch)<128 else B+"u%04x"%ord(ch) for ch in s)
open(p,"w",encoding="utf-8").write(s)
print(sum(1 for l in s.splitlines() if B+"u" in l), "lines escaped")
