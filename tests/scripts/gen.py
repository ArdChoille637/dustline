#!/usr/bin/env python3
"""Key-script builder for the Picoware simulator. Usage: gen.py "enter down*4 right*2 v" > out.txt
Tokens: key names, 'name*N' repeats. 4 frames between keys; 60-frame start wait."""
import sys
out = ["wait 60"]
for tok in sys.argv[1].split():
    k, n = (tok.rsplit("*", 1) + ["1"])[:2] if "*" in tok else (tok, "1")
    for _ in range(int(n)):
        out += ["keys " + k, "wait 6"]
out.append("wait 20")
print("\n".join(out))
