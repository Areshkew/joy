package main

import (
	"fmt"
	"os"
	"strconv"
)

func main() {
	n := 7
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	var order, work, left [16]int32
	checksum, most, round := 0, 0, 0
	for i := 0; i < n; i++ {
		order[i] = int32(i)
		left[i] = int32(i) + 1
	}
	for {
		for i := 0; i < n; i++ {
			work[i] = order[i]
		}
		flips := 0
		for work[0] != 0 {
			lo, hi := 0, int(work[0])
			for lo < hi {
				x := work[lo]
				work[lo] = work[hi]
				work[hi] = x
				lo++
				hi--
			}
			flips++
		}
		if flips > most {
			most = flips
		}
		if round%2 == 0 {
			checksum += flips
		} else {
			checksum -= flips
		}
		// The next order: turn the first k + 1 numbers by one place.
		k := 1
		for k < n {
			first := order[0]
			for i := 0; i < k; i++ {
				order[i] = order[i+1]
			}
			order[k] = first
			left[k]--
			if left[k] > 0 {
				break
			}
			left[k] = int32(k) + 1
			k++
		}
		if k >= n {
			break
		}
		round++
	}
	fmt.Println(checksum, most)
}
