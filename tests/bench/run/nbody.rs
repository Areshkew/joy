#[derive(Clone, Copy)]
struct Body { x: f64, y: f64, z: f64, vx: f64, vy: f64, vz: f64, mass: f64 }

fn step(b: &mut [Body], dt: f64) {
    for i in 0..b.len() {
        for k in i + 1..b.len() {
            let (dx, dy, dz) = (b[i].x - b[k].x, b[i].y - b[k].y, b[i].z - b[k].z);
            let d2 = dx * dx + dy * dy + dz * dz;
            let f = dt / (d2 * d2.sqrt());
            let (fi, fk) = (b[i].mass * f, b[k].mass * f);
            b[i].vx -= dx * fk; b[i].vy -= dy * fk; b[i].vz -= dz * fk;
            b[k].vx += dx * fi; b[k].vy += dy * fi; b[k].vz += dz * fi;
        }
    }
    for p in b.iter_mut() {
        p.x += dt * p.vx; p.y += dt * p.vy; p.z += dt * p.vz;
    }
}

fn energy(b: &[Body]) -> f64 {
    let mut e = 0.0;
    for i in 0..b.len() {
        e += 0.5 * b[i].mass * (b[i].vx * b[i].vx + b[i].vy * b[i].vy + b[i].vz * b[i].vz);
        for k in i + 1..b.len() {
            let (dx, dy, dz) = (b[i].x - b[k].x, b[i].y - b[k].y, b[i].z - b[k].z);
            e -= b[i].mass * b[k].mass / (dx * dx + dy * dy + dz * dz).sqrt();
        }
    }
    e
}

fn main() {
    let n: i64 = std::env::args().nth(1).map_or(1000, |s| s.parse().unwrap());
    let mut b = [Body { x: 0.0, y: 0.0, z: 0.0, vx: 0.0, vy: 0.0, vz: 0.0, mass: 0.0 }; 5];
    for i in 0..5 {
        let k = i as f64;
        b[i] = Body { x: 5.0 * k, y: 3.0 * k - 4.0, z: 0.25 * k * k, vx: 0.5 - 0.125 * k, vy: 0.75 * k - 1.0, vz: 0.0625 * k, mass: 40.0 / (1.0 + 30.0 * k) };
    }
    println!("{}", (energy(&b) * 1e9) as i64);
    for _ in 0..n { step(&mut b, 0.001); }
    println!("{}", (energy(&b) * 1e9) as i64);
}
