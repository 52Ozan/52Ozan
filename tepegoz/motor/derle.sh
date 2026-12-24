#!/bin/bash
# Kullanım: ISPC=ispc CIKTI=dizin ./derle.sh   (ispc.github.io'dan ISPC, g++ ve OpenMP gerekir)
set -e; cd "$(dirname "$0")"; O=${CIKTI:-.}; T=${HEDEF:-avx512spr-x16}
${ISPC:-ispc} kerr.ispc -O3 --opt=fast-math --target=$T --pic -o $O/kerr.o -h $O/kerr_ispc.h 2> $O/ispc.log || { cat $O/ispc.log; exit 1; }
g++ -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp -shared -fPIC -I$O kare.cpp $O/kerr.o -o $O/libkerr.so
