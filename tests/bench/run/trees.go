package main

import (
	"fmt"
	"os"
	"strconv"
)

type Node struct{ left, right *Node }

func grow(depth int) *Node {
	if depth == 0 {
		return &Node{}
	}
	return &Node{grow(depth - 1), grow(depth - 1)}
}

func count(t *Node) int {
	if t.left == nil {
		return 1
	}
	return 1 + count(t.left) + count(t.right)
}

func main() {
	n := 8
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	old := grow(n)
	all := 0
	for depth := 4; depth <= n; depth += 2 {
		for i := 0; i < 1<<(n-depth+4); i++ {
			all += count(grow(depth))
		}
	}
	fmt.Println(all, count(old))
}
