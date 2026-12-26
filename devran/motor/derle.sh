#!/bin/sh
# AVX-512 destekli Linux. Çıktı: libdevran.so
cd "$(dirname "$0")" && g++ -O3 -march=native -mprefer-vector-width=512 -ffast-math -fno-finite-math-only -fopenmp -shared -fPIC motor.cpp -o libdevran.so -lembree4
