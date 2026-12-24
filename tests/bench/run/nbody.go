package main

import (
	"fmt"
	"math"
	"os"
	"strconv"
)

type Body struct{ x, y, z, vx, vy, vz, mass float64 }

func step(b []Body, dt float64) {
	for i := range b {
		p := &b[i]
		for k := i + 1; k < len(b); k++ {
			q := &b[k]
			dx, dy, dz := p.x-q.x, p.y-q.y, p.z-q.z
			d2 := dx*dx + dy*dy + dz*dz
			f := dt / (d2 * math.Sqrt(d2))
			fi, fk := p.mass*f, q.mass*f
			p.vx -= dx * fk
			p.vy -= dy * fk
			p.vz -= dz * fk
			q.vx += dx * fi
			q.vy += dy * fi
			q.vz += dz * fi
		}
	}
	for i := range b {
		p := &b[i]
		p.x += dt * p.vx
		p.y += dt * p.vy
		p.z += dt * p.vz
	}
}

func energy(b []Body) float64 {
	e := 0.0
	for i := range b {
		p := &b[i]
		e += 0.5 * p.mass * (p.vx*p.vx + p.vy*p.vy + p.vz*p.vz)
		for k := i + 1; k < len(b); k++ {
			q := &b[k]
			dx, dy, dz := p.x-q.x, p.y-q.y, p.z-q.z
			e -= p.mass * q.mass / math.Sqrt(dx*dx+dy*dy+dz*dz)
		}
	}
	return e
}

func main() {
	n := 1000
	if len(os.Args) > 1 {
		n, _ = strconv.Atoi(os.Args[1])
	}
	b := make([]Body, 5)
	for i := range b {
		k := float64(i)
		b[i] = Body{5.0 * k, 3.0*k - 4.0, 0.25 * k * k, 0.5 - 0.125*k, 0.75*k - 1.0, 0.0625 * k, 40.0 / (1.0 + 30.0*k)}
	}
	fmt.Println(int64(energy(b) * 1e9))
	for i := 0; i < n; i++ {
		step(b, 0.001)
	}
	fmt.Println(int64(energy(b) * 1e9))
}
