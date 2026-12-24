package main

import (
	"fmt"
	"math"
	"os"
	"strconv"
)

func element(i, k int) float64 { return 1.0 / float64((i+k)*(i+k+1)/2+i+1) }

func times(v, out []float64) {
	for i := range out {
		sum := 0.0
		for k := range v {
			sum += element(i, k) * v[k]
		}
		out[i] = sum
	}
}

func timesTurned(v, out []float64) {
	for i := range out {
		sum := 0.0
		for k := range v {
			sum += element(k, i) * v[k]
		}
		out[i] = sum
	}
}

func main() {
	n := 100
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	u, v, t := make([]float64, n), make([]float64, n), make([]float64, n)
	for i := range u {
		u[i] = 1.0
	}
	for i := 0; i < 10; i++ {
		times(u, t)
		timesTurned(t, v)
		times(v, t)
		timesTurned(t, u)
	}
	uv, vv := 0.0, 0.0
	for i := range u {
		uv += u[i] * v[i]
		vv += v[i] * v[i]
	}
	fmt.Println(int64(math.Sqrt(uv/vv) * 1e12))
}
