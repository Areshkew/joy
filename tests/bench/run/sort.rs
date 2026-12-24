fn sort(a: &mut [u64], from: usize, hi: usize) {
    let mut lo = from;
    while hi - lo > 16 {
        let (x, y, z) = (a[lo], a[lo + (hi - lo) / 2], a[hi - 1]);
        let pivot = if x < y { if y < z { y } else if x < z { z } else { x } } else if x < z { x } else if y < z { z } else { y };
        let (mut i, mut k) = (lo, hi - 1);
        loop {
            while a[i] < pivot { i += 1; }
            while pivot < a[k] { k -= 1; }
            if i >= k { break; }
            let t = a[i];
            a[i] = a[k];
            a[k] = t;
            i += 1;
            k -= 1;
        }
        sort(a, lo, i);
        lo = i;
    }
    for i in lo + 1..hi {
        let x = a[i];
        let mut k = i;
        while k > lo && x < a[k - 1] { a[k] = a[k - 1]; k -= 1; }
        a[k] = x;
    }
}

fn main() {
    let n: usize = std::env::args().nth(1).map_or(1000, |s| s.parse().unwrap());
    let mut a = vec![0u64; n];
    let (mut seed, mut sum) = (1u64, 0u64);
    for i in 0..n {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        a[i] = seed >> 20;
    }
    sort(&mut a, 0, n);
    let mut wrong = 0;
    for i in 0..n {
        if i > 0 && a[i] < a[i - 1] { wrong += 1; }
        sum = sum.wrapping_mul(31).wrapping_add(a[i]);
    }
    println!("{} {}", wrong, sum);
}
