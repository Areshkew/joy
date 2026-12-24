fn element(i: usize, k: usize) -> f64 { 1.0 / ((i + k) * (i + k + 1) / 2 + i + 1) as f64 }

fn times(v: &[f64], out: &mut [f64]) {
    for i in 0..out.len() {
        let mut sum = 0.0;
        for k in 0..v.len() { sum += element(i, k) * v[k]; }
        out[i] = sum;
    }
}

fn times_turned(v: &[f64], out: &mut [f64]) {
    for i in 0..out.len() {
        let mut sum = 0.0;
        for k in 0..v.len() { sum += element(k, i) * v[k]; }
        out[i] = sum;
    }
}

fn main() {
    let n: usize = std::env::args().nth(1).map_or(100, |s| s.parse().unwrap());
    let (mut u, mut v, mut t) = (vec![1.0; n], vec![0.0; n], vec![0.0; n]);
    for _ in 0..10 {
        times(&u, &mut t);
        times_turned(&t, &mut v);
        times(&v, &mut t);
        times_turned(&t, &mut u);
    }
    let (mut uv, mut vv) = (0.0, 0.0);
    for i in 0..n {
        uv += u[i] * v[i];
        vv += v[i] * v[i];
    }
    println!("{}", ((uv / vv as f64).sqrt() * 1e12) as i64);
}
