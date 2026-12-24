package main

import (
	"fmt"
	"os"
	"strconv"
)

func main() {
	n := 1
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	n <<= 20
	text := make([]byte, n)
	seed, hash := uint64(1), uint64(0xCBF29CE484222325)
	for i := range text {
		seed = seed*6364136223846793005 + 1442695040888963407
		c := seed >> 59
		if c < 26 {
			text[i] = 'a' + byte(c)
		} else if c < 31 {
			text[i] = ' '
		} else {
			text[i] = '\n'
		}
	}
	lines, words, found := 0, 0, 0
	var counts [256]int
	inWord := false
	for _, c := range text {
		counts[c]++
		if c == '\n' {
			lines++
		}
		if c == ' ' || c == '\n' {
			inWord = false
		} else if !inWord {
			inWord = true
			words++
		}
	}
	for i := 0; i+3 <= n; i++ {
		if text[i] == 'j' && text[i+1] == 'o' && text[i+2] == 'y' {
			found++
		}
	}
	for i := range text {
		if text[i] >= 'a' && text[i] <= 'z' {
			text[i] -= 32
		}
	}
	for _, c := range text {
		hash = (hash ^ uint64(c)) * 0x100000001B3
	}
	fmt.Println(lines, words, found, counts['e'], hash)
}
