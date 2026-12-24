package main

import (
	"fmt"
	"os"
	"strconv"
)

type Entry struct{ key, value uint64 }
type Map struct {
	entries []Entry
	mask    uint64
	shift   uint
	count   int
}

// The place of key, or the free one where it belongs. A key of 0 is a free place.
func (m *Map) find(key uint64) *Entry {
	i := key * 0x9E3779B97F4A7C15 >> m.shift
	for m.entries[i].key != key && m.entries[i].key != 0 {
		i = (i + 1) & m.mask
	}
	return &m.entries[i]
}

func main() {
	n := 1000
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	bits := uint(4)
	for 1<<bits < 2*n {
		bits++
	}
	m := Map{make([]Entry, 1<<bits), 1<<bits - 1, 64 - bits, 0}
	seed, limit, sum := uint64(1), 2*uint64(n), uint64(0)
	found := 0
	for i := 0; i < n; i++ {
		seed = seed*6364136223846793005 + 1442695040888963407
		key := (seed>>20)%limit + 1
		e := m.find(key)
		if e.key == 0 {
			e.key = key
			m.count++
		}
		e.value += uint64(i)
	}
	for i := 0; i < 3*n; i++ {
		seed = seed*6364136223846793005 + 1442695040888963407
		e := m.find((seed>>20)%limit + 1)
		if e.key != 0 {
			found++
			sum += e.value
		}
	}
	fmt.Println(m.count, found, sum)
}
