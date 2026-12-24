fn multiply(a: &[f64], b: &[f64], c: &mut [f64], n: usize) {
    for i in 0..n {
        for k in 0..n { c[i * n + k] = 0.0; }
        for m in 0..n {
            let x = a[i * n + m];
            for k in 0..n { c[i * n + k] += x * b[m * n + k]; }
        }
    }
}

fn main() {
    let n: usize = std::env::args().nth(1).map_or(50, |s| s.parse().unwrap());
    let (mut a, mut b, mut c) = (vec![0.0; n * n], vec![0.0; n * n], vec![0.0; n * n]);
    for i in 0..n * n {
        a[i] = (i % 17) as f64 * 0.5;
        b[i] = (i % 13) as f64 - 6.0;
    }
    multiply(&a, &b, &mut c, n);
    multiply(&c, &b, &mut a, n);
    let mut sum = 0.0;
    for i in 0..n { sum += a[i * n + i]; }
    println!("{}", (sum * 1000.0) as i64);
}
