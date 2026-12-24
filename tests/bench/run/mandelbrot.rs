fn steps(cr: f64, ci: f64) -> i64 {
    let (mut zr, mut zi) = (0.0, 0.0);
    let mut i = 0;
    while i < 100 {
        let (r2, i2) = (zr * zr, zi * zi);
        if r2 + i2 > 4.0 { break; }
        zi = 2.0 * zr * zi + ci;
        zr = r2 - i2 + cr;
        i += 1;
    }
    i
}

fn main() {
    let n: i64 = std::env::args().nth(1).map_or(100, |s| s.parse().unwrap());
    let (mut inside, mut all) = (0, 0);
    for y in 0..n {
        for x in 0..n {
            let s = steps(3.0 * x as f64 / n as f64 - 2.0, 3.0 * y as f64 / n as f64 - 1.5);
            if s == 100 { inside += 1; }
            all += s;
        }
    }
    println!("{} {}", inside, all);
}
