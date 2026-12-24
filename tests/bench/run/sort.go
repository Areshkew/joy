package main

import (
	"fmt"
	"os"
	"strconv"
)

func middle(x, y, z uint64) uint64 {
	if x < y {
		if y < z {
			return y
		}
		if x < z {
			return z
		}
		return x
	}
	if x < z {
		return x
	}
	if y < z {
		return z
	}
	return y
}

func sort(a []uint64, lo, hi int) {
	for hi-lo > 16 {
		pivot := middle(a[lo], a[lo+(hi-lo)/2], a[hi-1])
		i, k := lo, hi-1
		for {
			for a[i] < pivot {
				i++
			}
			for pivot < a[k] {
				k--
			}
			if i >= k {
				break
			}
			t := a[i]
			a[i] = a[k]
			a[k] = t
			i++
			k--
		}
		sort(a, lo, i)
		lo = i
	}
	for i := lo + 1; i < hi; i++ {
		x := a[i]
		k := i
		for k > lo && x < a[k-1] {
			a[k] = a[k-1]
			k--
		}
		a[k] = x
	}
}

func main() {
	n := 1000
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	a := make([]uint64, n)
	seed, sum := uint64(1), uint64(0)
	for i := range a {
		seed = seed*6364136223846793005 + 1442695040888963407
		a[i] = seed >> 20
	}
	sort(a, 0, n)
	wrong := 0
	for i := range a {
		if i > 0 && a[i] < a[i-1] {
			wrong++
		}
		sum = sum*31 + a[i]
	}
	fmt.Println(wrong, sum)
}
