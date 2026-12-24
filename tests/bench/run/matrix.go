package main

import (
	"fmt"
	"os"
	"strconv"
)

func multiply(a, b, c []float64, n int) {
	for i := 0; i < n; i++ {
		for k := 0; k < n; k++ {
			c[i*n+k] = 0
		}
		for m := 0; m < n; m++ {
			x := a[i*n+m]
			for k := 0; k < n; k++ {
				c[i*n+k] += x * b[m*n+k]
			}
		}
	}
}

func main() {
	n := 50
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	a, b, c := make([]float64, n*n), make([]float64, n*n), make([]float64, n*n)
	for i := range a {
		a[i] = float64(i%17) * 0.5
		b[i] = float64(i%13) - 6.0
	}
	multiply(a, b, c, n)
	multiply(c, b, a, n)
	sum := 0.0
	for i := 0; i < n; i++ {
		sum += a[i*n+i]
	}
	fmt.Println(int64(sum * 1000.0))
}
