package main

import (
	"fmt"
	"os"
	"strconv"
)

func steps(cr, ci float64) int {
	zr, zi := 0.0, 0.0
	i := 0
	for i < 100 {
		r2, i2 := zr*zr, zi*zi
		if r2+i2 > 4.0 {
			break
		}
		zi = 2.0*zr*zi + ci
		zr = r2 - i2 + cr
		i++
	}
	return i
}

func main() {
	n := 100
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	inside, all := 0, 0
	for y := 0; y < n; y++ {
		for x := 0; x < n; x++ {
			s := steps(3.0*float64(x)/float64(n)-2.0, 3.0*float64(y)/float64(n)-1.5)
			if s == 100 {
				inside++
			}
			all += s
		}
	}
	fmt.Println(inside, all)
}
