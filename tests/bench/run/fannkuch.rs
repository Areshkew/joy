fn main() {
    let n: usize = std::env::args().nth(1).map_or(7, |s| s.parse().unwrap());
    let mut order = [0i32; 16];
    let mut work = [0i32; 16];
    let mut left = [0i32; 16];
    let (mut checksum, mut most, mut round) = (0i64, 0i64, 0i64);
    for i in 0..n { order[i] = i as i32; left[i] = i as i32 + 1; }
    loop {
        for i in 0..n { work[i] = order[i]; }
        let mut flips = 0;
        while work[0] != 0 {
            let (mut lo, mut hi) = (0, work[0] as usize);
            while lo < hi {
                let x = work[lo];
                work[lo] = work[hi];
                work[hi] = x;
                lo += 1;
                hi -= 1;
            }
            flips += 1;
        }
        if flips > most { most = flips; }
        checksum += if round % 2 == 0 { flips } else { -flips };
        // The next order: turn the first k + 1 numbers by one place.
        let mut k = 1;
        while k < n {
            let first = order[0];
            for i in 0..k { order[i] = order[i + 1]; }
            order[k] = first;
            left[k] -= 1;
            if left[k] > 0 { break; }
            left[k] = k as i32 + 1;
            k += 1;
        }
        if k >= n { break; }
        round += 1;
    }
    println!("{} {}", checksum, most);
}
